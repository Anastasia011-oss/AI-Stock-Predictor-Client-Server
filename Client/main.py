import tkinter as tk
from tkinter import messagebox
import traceback

from interface import StockPredictorApp
from api_client import check_server


if __name__ == "__main__":

    root = tk.Tk()
    root.withdraw()

    try:

        if not check_server():

            messagebox.showerror(
                "Connection error",
                "Server is not running.\n"
                "Please start Server/main.py first."
            )

            root.destroy()

        else:

            root.deiconify()

            app = StockPredictorApp(root)

            root.mainloop()

    except Exception as error:

        messagebox.showerror(
            "Application error",
            f"An error occurred:\n\n{error}\n\n"
            f"Details:\n{traceback.format_exc()}"
        )

        root.destroy()
