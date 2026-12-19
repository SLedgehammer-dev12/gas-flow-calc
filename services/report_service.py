import csv
from tkinter import filedialog, messagebox
from translations import t


def _csv_safe_cell(val):
    if isinstance(val, str) and val.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + val
    return val


class ReportService:
    def __init__(self, app):
        self.app = app

    def save_report(self):
        content = self.app.results_panel.get_report()
        if not content or not str(content).strip():
            messagebox.showwarning(t("dialog_info"), t("report_empty_warning"))
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo(t("dialog_success"), t("report_saved"))
        except Exception as e:
            messagebox.showerror(t("dialog_error"), str(e))

    def export_profile_to_csv(self):
        last_result = getattr(self.app, "last_result", None)
        if not last_result:
            messagebox.showinfo(t("dialog_info"), t("no_data"))
            return

        profile_data = last_result.get("profile_data")
        if not profile_data or not profile_data.get("distance"):
            messagebox.showinfo(t("dialog_info"), t("no_profile"))
            return

        d_list = profile_data.get("distance", [])
        p_list = profile_data.get("pressure", [])
        v_list = profile_data.get("velocity", [])
        if len({len(d_list), len(p_list), len(v_list)}) > 1 and hasattr(self.app, "log_message"):
            self.app.log_message(t("profile_length_mismatch"), level="WARNING")

        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([t("col_distance"), t("col_pressure"), t("col_velocity")])
                for dist, press, vel in zip(d_list, p_list, v_list):
                    writer.writerow([_csv_safe_cell(dist), _csv_safe_cell(press), _csv_safe_cell(vel)])
            messagebox.showinfo(t("dialog_success"), t("report_saved"))
        except Exception as e:
            messagebox.showerror(t("dialog_error"), str(e))
