from tkinter import ttk


def page_heading(parent, title, subtitle):
    ttk.Label(parent, text=title, style="Title.TLabel").pack(anchor="w")
    ttk.Label(parent, text=subtitle, style="Subtitle.TLabel").pack(anchor="w", pady=(4, 20))


def make_table(parent, columns, headings, height=12):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
    for col, heading in zip(columns, headings):
        tree.heading(col, text=heading)
        tree.column(col, width=130, minwidth=80, anchor="w")
    yscroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    xscroll = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
    tree.grid(row=0, column=0, sticky="nsew")
    yscroll.grid(row=0, column=1, sticky="ns")
    xscroll.grid(row=1, column=0, sticky="ew")
    frame.grid_rowconfigure(0, weight=1)
    frame.grid_columnconfigure(0, weight=1)
    return tree


def clear_table(tree):
    for item in tree.get_children():
        tree.delete(item)
