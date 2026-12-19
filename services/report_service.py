import csv
from tkinter import filedialog, messagebox
from translations import t


class ReportService:
    def __init__(self, app):
        self.app = app

    def save_report(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")],
        )
        if not path:
            return
        content = self.app.results_panel.get_report()
        if not content or not str(content).strip():
            messagebox.showwarning(t("dialog_info"), t("report_empty_warning"))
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
                for dist, press, vel in zip(
                    profile_data.get("distance", []),
                    profile_data.get("pressure", []),
                    profile_data.get("velocity", []),
                ):
                    writer.writerow([dist, press, vel])
            messagebox.showinfo(t("dialog_success"), t("report_saved"))
        except Exception as e:
            messagebox.showerror(t("dialog_error"), str(e))
