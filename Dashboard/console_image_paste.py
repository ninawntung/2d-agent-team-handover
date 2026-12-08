"""Paste project-local screenshot references into the owning native console.

The clipboard is read only on an explicit image Ctrl+V, never replaced. No Enter
is sent. References work even when a CLI cannot decode the Windows clipboard.
"""
import ctypes
from ctypes import wintypes as w
import threading
import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4
import queue


def save_clipboard_image(session_folder, grab=None):
    if grab is None:
        from PIL import ImageGrab
        grab = ImageGrab.grabclipboard
    folder = Path(session_folder).resolve()
    data = json.loads((folder / 'session.json').read_text(encoding='utf-8'))
    project = data.get('project_path')
    if not project or not Path(project).is_absolute() or not Path(project).is_dir():
        raise ValueError('A valid project folder is required for screenshot paste')
    image = grab()
    from PIL import Image
    if not isinstance(image, Image.Image):
        raise ValueError('Clipboard does not contain a bitmap screenshot')
    destination = Path(project) / 'CLI Attachments'
    destination.mkdir(exist_ok=True)
    path = destination / (datetime.now().strftime('screenshot-%Y%m%d-%H%M%S-') + uuid4().hex[:8] + '.png')
    image.save(path, format='PNG')
    return path.resolve()


def image_reference(path):
    return f' [Screenshot: "{Path(path).as_posix()}"] '


def write_reference(text):
    import win32console
    import win32file
    # Explicit console input: a wrapper's inherited stdin may be redirected.
    raw = win32file.CreateFile('CONIN$', win32file.GENERIC_READ | win32file.GENERIC_WRITE,
        win32file.FILE_SHARE_READ | win32file.FILE_SHARE_WRITE, None, win32file.OPEN_EXISTING, 0, None)
    handle = win32console.PyConsoleScreenBufferType(raw)
    records = []
    units = text.encode('utf-16-le')
    for offset in range(0, len(units), 2):
        for down in (True, False):
            r = win32console.PyINPUT_RECORDType(win32console.KEY_EVENT)
            r.KeyDown, r.RepeatCount = down, 1
            r.VirtualKeyCode, r.ControlKeyState = 0, 0
            r.Char = chr(int.from_bytes(units[offset:offset + 2], 'little'))
            records.append(r)
    handle.WriteConsoleInput(records)


def should_forward(vk, ctrl, alt, foreground, owner, has_image, injected=False):
    return bool(vk == 0x56 and ctrl and not alt and owner and
                foreground == owner and has_image and not injected)


def write_image_paste():
    import win32console
    records = []
    for down in (True, False):
        r = win32console.PyINPUT_RECORDType(win32console.KEY_EVENT)
        r.KeyDown, r.RepeatCount = down, 1
        r.VirtualKeyCode, r.VirtualScanCode = 0x56, 0x2f
        r.Char, r.ControlKeyState = '\x16', 0x0008  # LEFT_CTRL_PRESSED
        records.append(r)
    win32console.GetStdHandle(win32console.STD_INPUT_HANDLE).WriteConsoleInput(records)


class ImagePasteBridge:
    def __init__(self, session_folder=None):
        self.session_folder = Path(session_folder) if session_folder else None
        self.jobs = queue.Queue()
        self.ready = threading.Event()
        self.error = None
        self.thread_id = None
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self.thread.start()
        if not self.ready.wait(3) or self.error:
            raise RuntimeError(self.error or 'Image paste helper did not start')
        return self

    def close(self):
        self.jobs.put(None)
        if self.thread_id:
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, 0x12, 0, 0)
            self.thread.join(2)

    def _paste_worker(self):
        while self.jobs.get() is not None:
            try:
                path = save_clipboard_image(self.session_folder)
                write_reference(image_reference(path))
                self._status('pasted', path=str(path))
            except Exception as error:
                self._status('error', message=str(error))
                # Keep the clipboard unchanged; allow the CLI's native handler
                # as a last resort if exporting the image failed.
                try:
                    write_image_paste()
                except Exception:
                    pass

    def _status(self, state, **details):
        if self.session_folder:
            from agent_sessions import atomic_json
            atomic_json(self.session_folder / 'image-paste.json',
                dict(state=state, updated=datetime.now().isoformat(), **details))

    def _run(self):
        user = ctypes.WinDLL('user32', use_last_error=True)
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        result_type = ctypes.c_ssize_t
        callback_type = ctypes.WINFUNCTYPE(result_type, ctypes.c_int, w.WPARAM, w.LPARAM)
        class Key(ctypes.Structure):
            _fields_ = [('vk', w.DWORD), ('scan', w.DWORD), ('flags', w.DWORD),
                        ('time', w.DWORD), ('extra', ctypes.c_size_t)]
        user.SetWindowsHookExW.argtypes = [ctypes.c_int, callback_type, w.HINSTANCE, w.DWORD]
        user.SetWindowsHookExW.restype = w.HANDLE
        user.CallNextHookEx.argtypes = [w.HANDLE, ctypes.c_int, w.WPARAM, w.LPARAM]
        user.CallNextHookEx.restype = result_type
        user.UnhookWindowsHookEx.argtypes = [w.HANDLE]
        user.GetForegroundWindow.restype = w.HWND
        kernel.GetConsoleWindow.restype = w.HWND
        kernel.GetModuleHandleW.restype = w.HMODULE
        owner = kernel.GetConsoleWindow()
        held = False
        hook = None
        mutex = None

        @callback_type
        def callback(code, message, address):
            nonlocal held
            if code >= 0:
                key = ctypes.cast(address, ctypes.POINTER(Key)).contents
                if key.vk == 0x56 and message in (0x101, 0x105) and held:
                    held = False
                    return 1
                if key.vk == 0x56 and message in (0x100, 0x104):
                    matches = should_forward(key.vk, user.GetAsyncKeyState(0x11) & 0x8000,
                        user.GetAsyncKeyState(0x12) & 0x8000, user.GetForegroundWindow(), owner,
                        any(user.IsClipboardFormatAvailable(f) for f in (2, 8, 17)), key.flags & 0x10)
                    if matches:
                        try:
                            if not held:
                                if self.session_folder:
                                    self.jobs.put(True)
                                else:
                                    write_image_paste()
                            held = True
                            return 1
                        except Exception:
                            pass  # Never consume a paste we could not forward.
            return user.CallNextHookEx(hook, code, message, address)

        try:
            if not owner:
                raise RuntimeError('No owning console window')
            kernel.CreateMutexW.argtypes = [ctypes.c_void_p, w.BOOL, w.LPCWSTR]
            kernel.CreateMutexW.restype = w.HANDLE
            kernel.CloseHandle.argtypes = [w.HANDLE]
            mutex = kernel.CreateMutexW(None, False, f'Local\\AstraImageReferencePaste-{owner}')
            if not mutex:
                raise ctypes.WinError(ctypes.get_last_error())
            if ctypes.get_last_error() == 183:
                self.ready.set()
                return  # Already served by a current helper in this console.
            if self.session_folder:
                threading.Thread(target=self._paste_worker, daemon=True).start()
            self.thread_id = kernel.GetCurrentThreadId()
            msg = w.MSG()
            user.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
            hook = user.SetWindowsHookExW(13, callback, kernel.GetModuleHandleW(None), 0)
            if not hook:
                raise ctypes.WinError(ctypes.get_last_error())
            self._status('ready', mode='project-image-reference')
            self.ready.set()
            while user.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user.TranslateMessage(ctypes.byref(msg))
                user.DispatchMessageW(ctypes.byref(msg))
        except Exception as error:
            self.error = str(error)
            self.ready.set()
        finally:
            if hook:
                user.UnhookWindowsHookEx(hook)
            if mutex:
                kernel.CloseHandle(mutex)


def attach_running_session(session_folder):
    """Upgrade one existing dashboard console without restarting its CLI."""
    import time
    from agent_sessions import SessionManager
    folder = Path(session_folder).resolve()
    manager = SessionManager(folder.parent.parent)
    data = manager._read(folder.name)
    if not manager._alive(data):
        raise RuntimeError('The owning dashboard console is no longer running')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.FreeConsole()
    if not kernel.AttachConsole(data['pid']):
        raise ctypes.WinError(ctypes.get_last_error())
    bridge = ImagePasteBridge(folder).start()
    try:
        while manager._alive(data) and bridge.thread.is_alive():
            time.sleep(1)
    finally:
        bridge.close()
        kernel.FreeConsole()


if __name__ == '__main__':
    import sys
    attach_running_session(sys.argv[1])
