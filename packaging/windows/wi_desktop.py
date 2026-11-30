"""WI Windows desktop manager.

Normal launch: Mission Control manager window.
--server: internal child mode used by the manager.
--diagnose / --support-bundle: privacy-minimized support tooling.
--import-legacy-secrets: one-time stdin import from the original Windows profile.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import webbrowser
from pathlib import Path
from tkinter import BOTH, LEFT, RIGHT, BooleanVar, StringVar, Tk, Toplevel, messagebox, ttk

APP_VERSION = "0.1.0-alpha.1"
DEFAULT_PORT = 8765
HOST = "127.0.0.1"


def _console_print(*values, **kwargs) -> None:
    """Windowed PyInstaller builds have no console streams; diagnostics still write files."""
    if sys.stdout is not None:
        print(*values, **kwargs)


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)).resolve()
    return Path(__file__).resolve().parents[2]


def _load_support():
    root = app_root()
    if not getattr(sys, "frozen", False):
        source = str(root / "src")
        if source not in sys.path:
            sys.path.insert(0, source)
    from wi.windows_desktop import (
        APP_VERSION as CORE_VERSION, AppPaths, CurrentUserDPAPIStore,
        append_launcher_log, collect_diagnostics, ensure_directories,
        export_support_bundle, load_or_create_owner_credentials, local_health,
        write_diagnostic_report,
    )
    return {
        "version": CORE_VERSION, "AppPaths": AppPaths,
        "CurrentUserDPAPIStore": CurrentUserDPAPIStore,
        "append_launcher_log": append_launcher_log,
        "collect_diagnostics": collect_diagnostics,
        "ensure_directories": ensure_directories,
        "export_support_bundle": export_support_bundle,
        "load_or_create_owner_credentials": load_or_create_owner_credentials,
        "local_health": local_health,
        "write_diagnostic_report": write_diagnostic_report,
    }


def _server_entry() -> int:
    support = _load_support()
    paths = support["AppPaths"].resolve()
    support["ensure_directories"](paths)
    token = os.environ.get("WI_OWNER_ACCESS_TOKEN", "")
    session_secret = os.environ.get("WI_OWNER_SESSION_SECRET", "")
    if len(token) < 32 or len(session_secret) < 32:
        credentials, _created = support["load_or_create_owner_credentials"](paths)
        token = credentials["owner_access_token"]
        session_secret = credentials["owner_session_secret"]
    os.environ.update({
        "WI_OWNER_ID": "FGT",
        "WI_OWNER_ACCESS_TOKEN": token,
        "WI_OWNER_SESSION_SECRET": session_secret,
        "WI_DATA_DIR": str(paths.data),
        "WI_BIND_HOST": HOST,
        "WI_PRIVATE_DEPLOYMENT": "false",
        "WI_LOCAL_TUNNEL_MODE": "false",
        "WI_PREPARE_RUNTIME_HOST": "false",
    })
    if not getattr(sys, "frozen", False):
        os.environ["PYTHONPATH"] = str(app_root() / "src")
    support["append_launcher_log"](paths, "Mission Control child process starting on loopback.")
    from wi import mission_control
    sys.argv = [
        "wi-mission-control", "--data-dir", str(paths.data),
        "--host", HOST, "--port", str(DEFAULT_PORT),
    ]
    mission_control.main()
    return 0


def _server_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--server"]
    return [sys.executable, str(Path(__file__).resolve()), "--server"]


def _set_startup_enabled(enabled: bool) -> None:
    if os.name != "nt":
        raise RuntimeError("Windows logon startup is available only on Windows")
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            command = f'"{sys.executable}" --autostart' if getattr(sys, "frozen", False) else (
                f'"{sys.executable}" "{Path(__file__).resolve()}" --autostart'
            )
            winreg.SetValueEx(key, "WI Mission Control", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "WI Mission Control")
            except FileNotFoundError:
                pass


def _startup_enabled() -> bool:
    if os.name != "nt":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run",
                            0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, "WI Mission Control")
            return True
    except OSError:
        return False


def _import_legacy_secrets() -> int:
    """Receive legacy owner secrets on stdin, DPAPI-protect them in a new v1 store."""
    if os.name != "nt":
        raise RuntimeError("Legacy PowerShell DPAPI migration can run only on Windows")
    payload = sys.stdin.read(16385)
    if len(payload) > 16384:
        raise ValueError("Legacy secret import payload exceeds its size limit")
    value = json.loads(payload)
    expected = {"owner_access_token", "owner_session_secret"}
    if not isinstance(value, dict) or set(value) != expected:
        raise ValueError("Legacy import must contain exactly the two WI bootstrap secrets")
    if any(not isinstance(value[k], str) or len(value[k].encode("utf-8")) < 32 for k in expected):
        raise ValueError("Both legacy secrets must contain at least 32 bytes")
    support = _load_support()
    paths = support["AppPaths"].resolve()
    store = support["CurrentUserDPAPIStore"](paths.secrets)
    if store._path("owner_access_token").exists() or store._path("owner_session_secret").exists():
        raise RuntimeError("Desktop DPAPI store already exists; refusing to overwrite it")
    support["ensure_directories"](paths)
    store.write("owner_access_token", value["owner_access_token"])
    store.write("owner_session_secret", value["owner_session_secret"])
    if store.status()["status"] != "READY":
        raise RuntimeError("Imported DPAPI store failed its decryptability check")
    _console_print("LEGACY_OWNER_SECRETS_IMPORTED; source files were not changed or deleted.")
    return 0


class WIDesktop:
    def __init__(self, root: Tk, *, autostart: bool = False):
        self.root = root
        self.support = _load_support()
        self.paths = self.support["AppPaths"].resolve()
        self.support["ensure_directories"](self.paths)
        self.process: subprocess.Popen | None = None
        self.log_handle = None
        self.bootstrap_token = ""
        self.status = StringVar(value="Detenido · preparado para el primer inicio")
        self.detail = StringVar(value="WI permanece en 127.0.0.1:8765; sin exposición LAN.")
        self.startup_var = BooleanVar(value=_startup_enabled())
        self.root.title("WI · Mission Control")
        self.root.geometry("760x520")
        self.root.minsize(680, 460)
        self._style()
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._refresh_status()
        if autostart:
            self.root.after(500, self.start_server)

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        self.root.configure(bg="#101827")
        style.configure("TFrame", background="#101827")
        style.configure("Panel.TFrame", background="#172337")
        style.configure("TLabel", background="#101827", foreground="#e8eef8", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#101827", foreground="#9fb0c7", font=("Segoe UI", 9))
        style.configure("Title.TLabel", background="#101827", foreground="#f6f9ff", font=("Segoe UI Semibold", 21))
        style.configure("PanelTitle.TLabel", background="#172337", foreground="#f6f9ff", font=("Segoe UI Semibold", 12))
        style.configure("Status.TLabel", background="#172337", foreground="#b8f3d0", font=("Segoe UI Semibold", 11))
        style.configure("TButton", font=("Segoe UI Semibold", 9), padding=(12, 8))
        style.configure("Accent.TButton", background="#2563eb", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#1d4ed8")])
        style.configure("TCheckbutton", background="#172337", foreground="#dce7f7")

    def _build(self):
        outer = ttk.Frame(self.root, padding=22)
        outer.pack(fill=BOTH, expand=True)
        header = ttk.Frame(outer)
        header.pack(fill="x")
        ttk.Label(header, text="WI", style="Title.TLabel").pack(side=LEFT)
        ttk.Label(header, text="  WINDOWS DESKTOP  ·  MISSION CONTROL",
                  style="Muted.TLabel").pack(side=LEFT, pady=(9, 0))
        ttk.Label(outer, text="Tu centro de operaciones inteligente, alojado localmente en este PC.",
                  style="Muted.TLabel").pack(anchor="w", pady=(5, 18))

        panel = ttk.Frame(outer, style="Panel.TFrame", padding=18)
        panel.pack(fill="x")
        ttk.Label(panel, text="Estado del sistema", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(panel, textvariable=self.status, style="Status.TLabel").pack(anchor="w", pady=(12, 4))
        ttk.Label(panel, textvariable=self.detail, style="Muted.TLabel", wraplength=680).pack(anchor="w")

        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=18)
        self.start_button = ttk.Button(actions, text="Iniciar WI", style="Accent.TButton",
                                        command=self.start_server)
        self.start_button.pack(side=LEFT, padx=(0, 8))
        self.stop_button = ttk.Button(actions, text="Detener", command=self.stop_server, state="disabled")
        self.stop_button.pack(side=LEFT, padx=(0, 8))
        ttk.Button(actions, text="Abrir Mission Control", command=self.open_dashboard).pack(side=LEFT)

        panel2 = ttk.Frame(outer, style="Panel.TFrame", padding=16)
        panel2.pack(fill="x")
        ttk.Label(panel2, text="Operación y diagnóstico", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 10))
        row = ttk.Frame(panel2, style="Panel.TFrame")
        row.pack(fill="x")
        ttk.Button(row, text="Ejecutar diagnóstico", command=self.run_diagnostics).pack(side=LEFT, padx=(0, 8))
        ttk.Button(row, text="Exportar paquete de soporte", command=self.export_support).pack(side=LEFT, padx=(0, 8))
        ttk.Button(row, text="Mostrar credencial Owner", command=self.show_bootstrap).pack(side=LEFT)
        ttk.Label(panel2, text="Los informes omiten secretos, sesiones, filas de la base de datos y credenciales del túnel.",
                  style="Muted.TLabel").pack(anchor="w", pady=(12, 0))

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(18, 0))
        ttk.Checkbutton(footer, text="Iniciar WI al iniciar sesión de Windows (opcional)",
                        variable=self.startup_var, command=self.toggle_startup).pack(anchor="w")
        ttk.Label(footer, text="Persistencia: %LOCALAPPDATA%\\WI  ·  Backups: Documents\\WI-Backups",
                  style="Muted.TLabel").pack(anchor="w", pady=(8, 0))
        ttk.Label(outer, text=f"Version {APP_VERSION}  ·  RuntimeHost, workers, providers, wallets and payments remain OFF",
                  style="Muted.TLabel").pack(anchor="w", pady=(14, 0))

    def _refresh_status(self):
        health = self.support["local_health"](DEFAULT_PORT)
        if self.process is not None and self.process.poll() is not None:
            code = self.process.returncode
            self.support["append_launcher_log"](self.paths, f"Mission Control exited with code {code}.")
            self._close_log()
            self.process = None
            self.status.set(f"Detenido · el proceso terminó (código {code})")
            self.detail.set("Ejecuta un diagnóstico para revisar el último estado.")
        elif health["status"] == "HEALTHY":
            self.status.set("En ejecución · Mission Control responde correctamente")
            self.detail.set("Origen local verificado · 127.0.0.1:8765 · historial íntegro.")
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal" if self.process is not None else "disabled")
        elif self.process is not None:
            self.status.set("Iniciando · esperando respuesta del motor")
            self.detail.set("El proceso está activo; el health check todavía no confirma servicio saludable.")
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
        else:
            self.status.set("Detenido · listo para iniciar")
            self.detail.set("Los datos y credenciales se guardan bajo el perfil actual de Windows.")
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
        self.root.after(2500, self._refresh_status)

    def _port_is_free(self) -> bool:
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.35)
            return sock.connect_ex((HOST, DEFAULT_PORT)) != 0

    def start_server(self):
        if self.process is not None and self.process.poll() is None:
            self.open_dashboard()
            return
        try:
            health = self.support["local_health"](DEFAULT_PORT)
            if health["status"] == "HEALTHY":
                messagebox.showinfo("WI ya está iniciado", "Mission Control responde en el puerto local 8765.")
                self.open_dashboard()
                return
            if not self._port_is_free():
                raise RuntimeError("El puerto 8765 está ocupado por otro proceso. No se iniciará un segundo servidor.")
            credentials, first_run = self.support["load_or_create_owner_credentials"](self.paths)
            env = os.environ.copy()
            env.update({
                "WI_OWNER_ID": "FGT",
                "WI_OWNER_ACCESS_TOKEN": credentials["owner_access_token"],
                "WI_OWNER_SESSION_SECRET": credentials["owner_session_secret"],
                "WI_DATA_DIR": str(self.paths.data),
                "WI_BIND_HOST": HOST,
                "WI_PRIVATE_DEPLOYMENT": "false",
                "WI_LOCAL_TUNNEL_MODE": "false",
                "WI_PREPARE_RUNTIME_HOST": "false",
            })
            if not getattr(sys, "frozen", False):
                env["PYTHONPATH"] = str(app_root() / "src")
            logfile = self.paths.logs / "launcher.log"
            self.log_handle = logfile.open("a", encoding="utf-8")
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            self.process = subprocess.Popen(
                _server_command(), cwd=str(app_root()), env=env,
                stdout=self.log_handle, stderr=subprocess.STDOUT,
                creationflags=flags,
            )
            self.bootstrap_token = credentials["owner_access_token"]
            self.status.set("Iniciando · verificando Mission Control")
            self.detail.set("Se comprobará HTTP health y la integridad del ledger antes de declarar el servicio saludable.")
            self.support["append_launcher_log"](self.paths, "Owner requested local Mission Control startup.")
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
            if first_run:
                self.root.after(800, lambda: self._show_bootstrap(self.bootstrap_token))
        except Exception as exc:
            self.support["append_launcher_log"](self.paths, f"Start rejected: {type(exc).__name__}: {exc}")
            messagebox.showerror("No se pudo iniciar WI", str(exc))

    def stop_server(self):
        process = self.process
        if process is None or process.poll() is not None:
            self.process = None
            self._close_log()
            self._refresh_status()
            return
        try:
            self.status.set("Deteniendo · cerrando el proceso local")
            try:
                ctrl_break = getattr(signal, "CTRL_BREAK_EVENT", signal.SIGTERM)
                process.send_signal(ctrl_break)
                process.wait(timeout=5)
            except Exception:
                process.terminate()
                process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)
        finally:
            self.process = None
            self._close_log()
            self.support["append_launcher_log"](self.paths, "Owner stopped local Mission Control.")
            self.status.set("Detenido")
            self.detail.set("El servidor local se ha detenido; los datos persistentes se conservaron.")
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")

    def _close_log(self):
        if self.log_handle is not None:
            try:
                self.log_handle.flush()
                self.log_handle.close()
            except Exception:
                pass
            self.log_handle = None

    def open_dashboard(self):
        webbrowser.open(f"http://{HOST}:{DEFAULT_PORT}/")

    def _show_bootstrap(self, token: str):
        dialog = Toplevel(self.root)
        dialog.title("Credencial inicial de WI · solo Owner")
        dialog.geometry("660x250")
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill=BOTH, expand=True)
        ttk.Label(frame, text="Guarda esta credencial en tu gestor de contraseñas.",
                  font=("Segoe UI Semibold", 12)).pack(anchor="w")
        ttk.Label(frame, text="Se solicita una vez para abrir la sesión Owner en Mission Control. No la compartas.",
                  wraplength=600).pack(anchor="w", pady=(8, 12))
        value = StringVar(value=token)
        entry = ttk.Entry(frame, textvariable=value, show="•", width=82)
        entry.pack(fill="x")
        reveal = BooleanVar(value=False)
        def toggle_reveal():
            entry.configure(show="" if reveal.get() else "•")
        ttk.Checkbutton(frame, text="Mostrar credencial", variable=reveal, command=toggle_reveal).pack(anchor="w", pady=8)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(8, 0))
        def copy_token():
            dialog.clipboard_clear()
            dialog.clipboard_append(token)
            messagebox.showinfo("Copiada", "Credencial copiada. Pégala en el campo Bootstrap credential de Mission Control.")
        ttk.Button(buttons, text="Copiar", command=copy_token).pack(side=LEFT)
        ttk.Button(buttons, text="Cerrar", command=dialog.destroy).pack(side=RIGHT)

    def show_bootstrap(self):
        try:
            store = self.support["CurrentUserDPAPIStore"](self.paths.secrets)
            self._show_bootstrap(store.read("owner_access_token"))
        except Exception as exc:
            messagebox.showerror("Credencial no disponible", str(exc))

    def run_diagnostics(self):
        try:
            report = self.support["collect_diagnostics"](self.paths, app_root=app_root())
            path = self.support["write_diagnostic_report"](self.paths, report)
            self.status.set(f"Diagnóstico generado · {report['result']}")
            self.detail.set(f"Informe: {path.name} · revisa checks y next_actions.")
            messagebox.showinfo("Diagnóstico WI", json.dumps({
                "result": report["result"], "health": report["health"]["status"],
                "database": report["database"]["status"], "secrets": report["secrets"]["status"],
                "next_actions": report["next_actions"],
            }, ensure_ascii=False, indent=2))
        except Exception as exc:
            messagebox.showerror("Diagnóstico fallido", str(exc))

    def export_support(self):
        try:
            report = self.support["collect_diagnostics"](self.paths, app_root=app_root())
            self.support["write_diagnostic_report"](self.paths, report)
            path = self.support["export_support_bundle"](self.paths, report)
            messagebox.showinfo("Paquete de soporte creado",
                                f"Archivo: {path}\nNo contiene base de datos ni secretos.")
            if os.name == "nt":
                os.startfile(str(path.parent))
        except Exception as exc:
            messagebox.showerror("No se pudo exportar", str(exc))

    def toggle_startup(self):
        try:
            _set_startup_enabled(bool(self.startup_var.get()))
            self.support["append_launcher_log"](self.paths,
                "Windows logon startup " + ("enabled by Owner" if self.startup_var.get() else "disabled by Owner") + ".")
        except Exception as exc:
            self.startup_var.set(not self.startup_var.get())
            messagebox.showerror("No se pudo cambiar el inicio automático", str(exc))

    def _on_close(self):
        if self.process is not None and self.process.poll() is None:
            if not messagebox.askyesno("Cerrar WI", "¿Detener Mission Control y cerrar el administrador?"):
                return
            self.stop_server()
        self.root.destroy()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WI Windows desktop manager")
    parser.add_argument("--server", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--autostart", action="store_true", help="Start Mission Control after sign-in")
    parser.add_argument("--diagnose", action="store_true", help="Write a privacy-minimized diagnostic report")
    parser.add_argument("--support-bundle", action="store_true", help="Export redacted diagnostics and launcher logs")
    parser.add_argument("--import-legacy-secrets", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="store_true", help="Print launcher version")
    parser.add_argument("--report", default=None, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.version:
        _console_print(APP_VERSION)
        return 0
    if args.server:
        _server_entry()
        return 0
    if args.import_legacy_secrets:
        return _import_legacy_secrets()
    if args.diagnose or args.support_bundle:
        try:
            support = _load_support()
            paths = support["AppPaths"].resolve()
            report = support["collect_diagnostics"](paths, app_root=app_root())
            if args.report:
                # A build smoke test must not mutate the user's %LOCALAPPDATA% profile.
                # Write directly to the explicit destination; only interactive diagnostics
                # persist reports under the WI profile.
                target = Path(args.report).expanduser().resolve()
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            else:
                target = support["write_diagnostic_report"](paths, report)
            _console_print(json.dumps(report, indent=2, ensure_ascii=False))
            if args.support_bundle:
                _console_print(f"Support bundle: {support['export_support_bundle'](paths, report)}")
            _console_print(f"Diagnostic report: {target}")
            return 0
        except Exception:
            import tempfile
            import traceback
            error_text = traceback.format_exc()
            candidates = []
            if args.report:
                candidates.append(Path(args.report).expanduser().resolve().with_suffix(".error.txt"))
            candidates.append(Path(tempfile.gettempdir()) / "WI-desktop-diagnostic-error.txt")
            saved = False
            for error_path in candidates:
                try:
                    error_path.parent.mkdir(parents=True, exist_ok=True)
                    error_path.write_text(error_text, encoding="utf-8")
                    _console_print(f"Diagnostic failure details: {error_path}")
                    saved = True
                    break
                except OSError:
                    continue
            if not saved:
                _console_print("Diagnostic failed; error details could not be written.")
            _console_print(error_text)
            return 1
    root = Tk()
    WIDesktop(root, autostart=args.autostart)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
