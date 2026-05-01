import tkinter as tk
from tkinter import messagebox

from game import HauntedHouseGame


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = HauntedHouseGame(root)
        root.mainloop()
    except Exception as error:
        messagebox.showerror("Application Error", f"Something went wrong:\n{error}")
