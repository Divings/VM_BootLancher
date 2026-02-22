import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import shutil
import shlex

def vboxmanage_path() -> str | None:
    # PATHから探す
    p = shutil.which("VBoxManage")
    if p:
        return p
    # Windowsでありがちな場所（参考程度）
    # 必要ならここに追加してもOK
    return None

def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "Unknown error")
    return p.stdout

def list_vms(vboxmanage: str) -> list[str]:
    out = run([vboxmanage, "list", "vms"])
    names: list[str] = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        # Example: "Ubuntu 24.04" {uuid}
        # shlex.splitでクォートを適切に外す
        try:
            name_part, _uuid_part = line.rsplit(" ", 1)
            name = shlex.split(name_part)[0]
            names.append(name)
        except Exception:
            # パースできない行は無視
            pass
    return names

def start_vm(vboxmanage: str, vm_name: str, headless: bool) -> None:
    vm_type = "headless" if headless else "gui"
    run([vboxmanage, "startvm", vm_name, "--type", vm_type])

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Anvelk VM")
        self.resizable(False, False)
        self.geometry("+250+200")

        self.vboxmanage = vboxmanage_path()
        if not self.vboxmanage:
            messagebox.showerror(
                "エラー",
                "VBoxManage が見つかりません。\n"
                "VirtualBox をインストールし、VBoxManage に PATH を通してください。"
            )
            self.destroy()
            return

        # state
        self.vm_names: list[str] = []
        self.selected_vm = tk.StringVar()
        self.headless_var = tk.BooleanVar(value=False)

        # UI
        pad = {"padx": 12, "pady": 8}
        frm = ttk.Frame(self)
        frm.pack(fill="both", expand=True, **pad)

        ttk.Label(frm, text="起動する仮想マシン").grid(row=0, column=0, sticky="w")
        self.combo = ttk.Combobox(frm, textvariable=self.selected_vm, state="readonly", width=36)
        self.combo.grid(row=1, column=0, sticky="we", pady=(4, 10))

        self.one_vm_label = ttk.Label(frm, text="", foreground="#444")
        self.one_vm_label.grid(row=2, column=0, sticky="w", pady=(0, 8))

        chk = ttk.Checkbutton(frm, text="ヘッドレスで起動（画面なし）", variable=self.headless_var)
        chk.grid(row=3, column=0, sticky="w")

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, sticky="we", pady=(12, 0))
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)

        self.refresh_btn = ttk.Button(btns, text="更新", command=self.refresh)
        self.refresh_btn.grid(row=0, column=0, sticky="we", padx=(0, 6))

        self.start_btn = ttk.Button(btns, text="起動", command=self.on_start)
        self.start_btn.grid(row=0, column=1, sticky="we", padx=(6, 0))

        self.status = ttk.Label(frm, text="準備中…")
        self.status.grid(row=5, column=0, sticky="w", pady=(10, 0))

        frm.columnconfigure(0, weight=1)

        self.refresh()

    def refresh(self):
        try:
            self.vm_names = list_vms(self.vboxmanage)
        except Exception as e:
            messagebox.showerror("エラー", f"VM一覧の取得に失敗しました。\n\n{e}")
            self.vm_names = []

        if not self.vm_names:
            self.combo["values"] = []
            self.selected_vm.set("")
            self.combo.configure(state="disabled")
            self.one_vm_label.configure(text="VMが見つかりません。")
            self.start_btn.configure(state="disabled")
            self.status.configure(text="VMなし")
            return

        self.combo["values"] = self.vm_names

        if len(self.vm_names) == 1:
            only = self.vm_names[0]
            self.selected_vm.set(only)
            self.combo.configure(state="disabled")  # 1台なら選択不要
            self.one_vm_label.configure(text=f"VMは1台だけ: {only}")
            self.start_btn.configure(state="normal")
            self.status.configure(text="ワンボタンで起動できます")
        else:
            # 複数なら選択可能
            self.combo.configure(state="readonly")
            if self.selected_vm.get() not in self.vm_names:
                self.selected_vm.set(self.vm_names[0])
            self.one_vm_label.configure(text=f"VMが {len(self.vm_names)} 台あります。選んで起動してください。")
            self.start_btn.configure(state="normal")
            self.status.configure(text="選択して起動")

    def on_start(self):
        vm = self.selected_vm.get().strip()
        if not vm:
            messagebox.showwarning("確認", "起動するVMが選択されていません。")
            return

        headless = self.headless_var.get()
        try:
            self.status.configure(text=f"起動中: {vm} …")
            self.update_idletasks()
            start_vm(self.vboxmanage, vm, headless=headless)
        except Exception as e:
            self.status.configure(text="失敗")
            messagebox.showerror("起動失敗", f"起動できませんでした。\n\n{e}")
            return

        self.status.configure(text=f"起動コマンド送信済み: {vm}")
        messagebox.showinfo("OK", f"起動しました（コマンド送信）:\n{vm}")

if __name__ == "__main__":
    # ttkテーマをちょい整える（任意）
    app = App()
    if app.winfo_exists():
        try:
            style = ttk.Style(app)
            if "clam" in style.theme_names():
                style.theme_use("clam")
        except Exception:
            pass
        app.mainloop()