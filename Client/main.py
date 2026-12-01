import tkinter as tk
from tkinter import messagebox

from interface import StockPredictorApp
from api_client import check_server


if __name__ == "__main__":

    if not check_server():

        root = tk.Tk()

        root.withdraw()

        messagebox.showerror(
            "Connection error",
            "Server is not running.\n"
            "Please start Server/main.py first."
        )

        root.destroy()

    else:

        root = tk.Tk()

        app = StockPredictorApp(root)

        root.mainloop()

