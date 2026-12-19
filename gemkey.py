from ctypes import *
from ctypes.wintypes import DWORD
import os
from pathlib import Path
path=Path(os.environ.get("LOCALAPPDATA") or Path.home()/"AppData"/"Local")/"WhyDrop"/"gemini.dpapi"
class Blob(Structure):
    _fields_=[("size",DWORD),("ptr",c_void_p)]
def crypt(data,encrypt):
    buf=create_string_buffer(data)
    src=Blob(len(data),addressof(buf))
    dest=Blob()
    fn=windll.crypt32.CryptProtectData if encrypt else windll.crypt32.CryptUnprotectData
    if not fn(byref(src),None,None,None,None,1,byref(dest)):raise WinError()
    try:return string_at(dest.ptr,dest.size)
    finally:windll.kernel32.LocalFree(c_void_p(dest.ptr))
def key():
    return crypt(path.read_bytes(),False).decode()
if __name__=='__main__':
    import tkinter as tk
    r=tk.Tk()
    r.title("WhyDrop | Connect Gemini")
    r.geometry("490x270+350+210")
    r.attributes("-topmost",True)
    tk.Label(r,text="Connect Gemini to Ask WhyDrop",font=("Segoe UI",16,"bold")).pack(pady=12)
    tk.Label(r,text="Paste your Google AI Studio key. Windows encrypts it for your user.\nQuestions and aggregate order summaries go to Google Gemini.\nSaving encrypts and verifies the key locally. API usage may incur charges.",font=("Segoe UI",10)).pack()
    e=tk.Entry(r,show="*",width=42,font=("Segoe UI",13))
    e.pack(pady=14)
    def save(*args):
        s=e.get().strip()
        if len(s)<20 or not s.isascii() or any(c.isspace() for c in s):
            msg.config(text="Paste the full key without spaces.")
            return
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(crypt(s.encode(),True))
            if key()!=s:
                raise RuntimeError("Encrypted key check failed.")
        except Exception as exc:
            msg.config(text=f"Could not save key: {exc}")
            return
        e.delete(0,'end')
        r.destroy()
    tk.Button(r,text="Save encrypted key",command=save,bg="#185aea",fg="white",font=("Segoe UI",11),padx=12).pack()
    msg=tk.Label(r,text="")
    msg.pack()
    r.bind('<Return>',save)
    r.after(150,e.focus_force)
    r.mainloop()
