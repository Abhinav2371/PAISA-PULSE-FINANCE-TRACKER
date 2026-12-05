# finance_tracker_gui.py — PAISA PULSE (Personal Finance & Expense Tracker)

# ==============================================================================
# STEP 1: Importing Libraries & Database Initialisation
# ==============================================================================
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class DatabaseManager:
    def __init__(self, db_name="finance_gui.db"):
        self.conn = sqlite3.connect(db_name)
        self.cur = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                t_date      TEXT NOT NULL,
                t_type      TEXT CHECK(t_type IN ('Income', 'Expense')),
                category    TEXT NOT NULL,
                description TEXT,
                amount      REAL NOT NULL CHECK (amount > 0),
                pay_mode    TEXT
            )
        """)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS budget (
                category      TEXT PRIMARY KEY,
                monthly_limit REAL NOT NULL CHECK (monthly_limit > 0)
            )
        """)
        self.conn.commit()

    # ==========================================================================
    # STEP 2: Setting Default Monthly Budget Limits
    # ==========================================================================
    def seed_default_budgets(self):
        budgets = [
            ("Rent", 12000), ("Groceries", 5000), ("Food", 2000),
            ("Transport", 2000), ("Bills", 4000), ("Shopping", 4000),
            ("Entertainment", 1500), ("Health", 1500), ("Education", 2000),
        ]
        self.cur.executemany(
            "INSERT OR IGNORE INTO budget VALUES (?, ?)", budgets
        )
        self.conn.commit()

    def update_budget(self, category, new_limit):
        self.cur.execute(
            "INSERT OR REPLACE INTO budget VALUES (?, ?)",
            (category, float(new_limit)),
        )
        self.conn.commit()

    # ==========================================================================
    # STEP 3: CRUD Operations (Add, Delete & Dynamic Search/Filter)
    # ==========================================================================
    def add_transaction(self, t_date, t_type, category, desc, amount, mode):
        self.cur.execute("""
            INSERT INTO transactions
            (t_date, t_type, category, description, amount, pay_mode)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (t_date, t_type, category, desc, float(amount), mode))
        self.conn.commit()

    def delete_transaction(self, txn_id):
        self.cur.execute("DELETE FROM transactions WHERE id = ?", (txn_id,))
        self.conn.commit()

    def fetch_transactions(self, search="", t_type="All", category="All"):
        query = "SELECT * FROM transactions WHERE 1=1"
        params = []
        if t_type != "All":
            query += " AND t_type = ?"
            params.append(t_type)
        if category != "All":
            query += " AND category = ?"
            params.append(category)
        if search.strip():
            query += " AND (description LIKE ? OR category LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        query += " ORDER BY t_date DESC, id DESC"
        return pd.read_sql(query, self.conn, params=params)

    # ==========================================================================
    # STEP 4: Sample Data Seeder (All 29 Sep-Nov 2026 Records)
    # ==========================================================================
    def seed_sample_data(self):
        count = self.cur.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        if count > 0:
            return
        fixed = [
            ("2026-09-01", "Income", "Salary", "Monthly salary", 45000, "Bank"),
            ("2026-09-02", "Expense", "Rent", "House rent", 12000, "Bank"),
            ("2026-10-01", "Income", "Salary", "Monthly salary", 45000, "Bank"),
            ("2026-10-02", "Expense", "Rent", "House rent", 12000, "Bank"),
            ("2026-11-01", "Income", "Salary", "Monthly salary", 45000, "Bank"),
            ("2026-11-02", "Expense", "Rent", "House rent", 12000, "Bank"),
            ("2026-10-18", "Income", "Freelance", "Website project", 8000, "UPI"),
            ("2026-11-21", "Income", "Freelance", "Logo design work", 5000, "UPI"),
            ("2026-09-05", "Expense", "Groceries", "Weekly groceries", 2450, "UPI"),
            ("2026-09-08", "Expense", "Food", "Dinner with friends", 1200, "Card"),
            ("2026-09-12", "Expense", "Transport", "Metro card recharge", 800, "UPI"),
            ("2026-09-15", "Expense", "Bills", "Electricity bill", 1850, "UPI"),
            ("2026-09-18", "Expense", "Shopping", "New shoes", 2999, "Card"),
            ("2026-09-22", "Expense", "Entertainment", "Movie tickets", 700, "UPI"),
            ("2026-09-26", "Expense", "Health", "Pharmacy", 650, "Cash"),
            ("2026-10-04", "Expense", "Groceries", "Weekly groceries", 2600, "UPI"),
            ("2026-10-09", "Expense", "Food", "Pizza and snacks", 950, "Card"),
            ("2026-10-11", "Expense", "Transport", "Petrol", 1500, "Cash"),
            ("2026-10-15", "Expense", "Bills", "Electricity + WiFi", 2300, "UPI"),
            ("2026-10-20", "Expense", "Shopping", "Festival clothes", 6500, "Card"),
            ("2026-10-24", "Expense", "Entertainment", "OTT subscription", 499, "Card"),
            ("2026-10-28", "Expense", "Education", "Online course", 1999, "UPI"),
            ("2026-11-03", "Expense", "Groceries", "Weekly groceries", 2300, "UPI"),
            ("2026-11-07", "Expense", "Food", "Restaurant", 1400, "Card"),
            ("2026-11-13", "Expense", "Transport", "Cab rides", 1100, "UPI"),
            ("2026-11-16", "Expense", "Bills", "Electricity + WiFi", 1950, "UPI"),
            ("2026-11-19", "Expense", "Shopping", "Headphones", 3499, "Card"),
            ("2026-11-23", "Expense", "Entertainment", "Concert tickets", 1800, "Card"),
            ("2026-11-27", "Expense", "Health", "Doctor visit", 900, "Cash"),
        ]
        for row in fixed:
            self.add_transaction(*row)

    # ==========================================================================
    # STEP 5: Financial KPI Summary & Category Report Queries
    # ==========================================================================
    def get_kpis(self):
        inc = self.cur.execute(
            "SELECT IFNULL(SUM(amount), 0) FROM transactions WHERE t_type='Income'"
        ).fetchone()[0]
        exp = self.cur.execute(
            "SELECT IFNULL(SUM(amount), 0) FROM transactions WHERE t_type='Expense'"
        ).fetchone()[0]
        savings = inc - exp
        rate = (savings / inc * 100) if inc > 0 else 0.0
        return {"income": inc, "expense": exp, "savings": savings, "rate": rate}

    def category_report(self):
        query = """
            SELECT category, COUNT(*) AS txns, SUM(amount) AS total
            FROM transactions WHERE t_type = 'Expense'
            GROUP BY category ORDER BY total DESC
        """
        df = pd.read_sql(query, self.conn)
        if not df.empty:
            df["percent"] = (df["total"] / df["total"].sum() * 100).round(1)
        return df

    # ==========================================================================
    # STEP 6: Monthly Income, Expense & Savings Summary
    # ==========================================================================
    def monthly_summary(self):
        query = """
            SELECT strftime('%Y-%m', t_date) AS month,
                   SUM(CASE WHEN t_type='Income' THEN amount ELSE 0 END) AS income,
                   SUM(CASE WHEN t_type='Expense' THEN amount ELSE 0 END) AS expense
            FROM transactions
            GROUP BY month ORDER BY month
        """
        df = pd.read_sql(query, self.conn)
        if not df.empty:
            df["savings"] = df["income"] - df["expense"]
            df["rate"] = df.apply(
                lambda r: round(r["savings"] / r["income"] * 100, 1)
                if r["income"] > 0 else 0.0,
                axis=1,
            )
        return df

    # ==========================================================================
    # STEP 7: Budget vs Actual Spending & Over-Budget Detection
    # ==========================================================================
    def budget_vs_actual(self, month="2026-11"):
        query = """
            SELECT b.category,
                   b.monthly_limit AS budget,
                   IFNULL(SUM(t.amount), 0) AS spent
            FROM budget b
            LEFT JOIN transactions t
              ON t.category = b.category
             AND t.t_type = 'Expense'
             AND strftime('%Y-%m', t.t_date) = ?
            GROUP BY b.category, b.monthly_limit
            ORDER BY b.monthly_limit DESC
        """
        df = pd.read_sql(query, self.conn, params=(month,))
        df["used_pct"] = (df["spent"] / df["budget"] * 100).round(1)
        df["status"] = df.apply(
            lambda r: "OVER BUDGET" if r["spent"] > r["budget"] else "OK",
            axis=1,
        )
        return df

    # ==========================================================================
    # STEP 8: Payment Mode Analysis & CSV Export Utility
    # ==========================================================================
    def payment_mode_summary(self):
        query = """
            SELECT pay_mode, COUNT(*) AS txns, SUM(amount) AS total
            FROM transactions WHERE t_type = 'Expense'
            GROUP BY pay_mode ORDER BY total DESC
        """
        return pd.read_sql(query, self.conn)

    def export_to_csv(self, filepath):
        df = pd.read_sql(
            "SELECT * FROM transactions ORDER BY t_date DESC", self.conn
        )
        df.to_csv(filepath, index=False)
        return len(df)


# ==============================================================================
# STEP 9: Embedded Matplotlib Pie Chart (Expense Distribution)
# ==============================================================================
def build_pie_figure(db):
    df = db.category_report()
    fig, ax = plt.subplots(figsize=(6.2, 4.6), dpi=110)
    if df.empty:
        ax.text(0.5, 0.5, "No expense data available", ha="center", va="center")
        ax.axis("off")
    else:
        ax.pie(
            df["total"],
            labels=df["category"],
            autopct="%1.1f%%",
            startangle=140,
            pctdistance=0.78,
            wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        )
    ax.set_title(
        "Expense Distribution by Category (Sep-Nov 2026)",
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout()
    return fig


# ==============================================================================
# STEP 10: Embedded Matplotlib Grouped Bar Chart (Monthly Income vs Expense)
# ==============================================================================
def build_monthly_bar_figure(db):
    df = db.monthly_summary()
    fig, ax = plt.subplots(figsize=(6.5, 4.3), dpi=110)
    if df.empty:
        ax.text(0.5, 0.5, "No monthly data available", ha="center", va="center")
        ax.axis("off")
    else:
        x = range(len(df))
        ax.bar(
            [i - 0.2 for i in x], df["income"], width=0.4,
            label="Income", color="#10b981"
        )
        ax.bar(
            [i + 0.2 for i in x], df["expense"], width=0.4,
            label="Expense", color="#ef4444"
        )
        ax.set_xticks(list(x))
        ax.set_xticklabels(df["month"])
        ax.set_ylabel("Amount (Rs.)")
        ax.legend()
        ax.grid(axis="y", alpha=0.3)
    ax.set_title("Monthly Income vs Expense", fontweight="bold")
    fig.tight_layout()
    return fig


# ==============================================================================
# STEP 11: Embedded Horizontal Bar Chart (Budget vs Actual Spending)
# ==============================================================================
def build_budget_barh_figure(db, month="2026-11"):
    df = db.budget_vs_actual(month).sort_values(["budget", "spent"])
    fig, ax = plt.subplots(figsize=(6.5, 4.5), dpi=110)
    if df.empty:
        ax.text(0.5, 0.5, "No budget data available", ha="center", va="center")
        ax.axis("off")
    else:
        y = range(len(df))
        spent_colors = [
            "#dc2626" if s > b else "#f97316"
            for s, b in zip(df["spent"], df["budget"])
        ]
        ax.barh(
            [i + 0.2 for i in y], df["budget"], height=0.4,
            label="Budget", color="#93c5fd"
        )
        ax.barh(
            [i - 0.2 for i in y], df["spent"], height=0.4,
            label="Actual Spent", color=spent_colors
        )
        ax.set_yticks(list(y))
        ax.set_yticklabels(df["category"])
        ax.set_xlabel("Amount (Rs.)")
        ax.legend()
    ax.set_title(f"Budget vs Actual Spending ({month})", fontweight="bold")
    fig.tight_layout()
    return fig


# ==============================================================================
# STEP 12: Embedded Line Chart (Cumulative Savings Growth Over Time)
# ==============================================================================
def build_savings_line_figure(db):
    df = pd.read_sql(
        "SELECT t_date, t_type, amount FROM transactions ORDER BY t_date, id",
        db.conn,
        parse_dates=["t_date"],
    )
    fig, ax = plt.subplots(figsize=(6.8, 4.2), dpi=110)
    if df.empty:
        ax.text(0.5, 0.5, "No transaction data available", ha="center", va="center")
        ax.axis("off")
    else:
        df["net"] = df["amount"].where(df["t_type"] == "Income", -df["amount"])
        df["balance"] = df["net"].cumsum()
        ax.plot(df["t_date"], df["balance"], marker="o", color="#2563eb")
        ax.fill_between(df["t_date"], df["balance"], alpha=0.15, color="#2563eb")
        ax.set_ylabel("Running Balance (Rs.)")
        ax.grid(alpha=0.3)
        fig.autofmt_xdate()
    ax.set_title("Savings Growth Over Time", fontweight="bold")
    fig.tight_layout()
    return fig


# ==============================================================================
# STEP 13: Main Tkinter GUI Application Window & Sidebar Navigation
# ==============================================================================
class FinanceTrackerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PAISA PULSE - Personal Finance & Expense Tracker")
        self.geometry("1180x720")
        self.configure(bg="#f8fafc")

        self.db = DatabaseManager()
        self.db.seed_default_budgets()
        self.db.seed_sample_data()

        self.setup_styles()
        self.build_sidebar()

        self.content_area = tk.Frame(self, bg="#f8fafc")
        self.content_area.pack(side="right", fill="both", expand=True)

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_dashboard()

    def setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
            background="#1e293b",
            foreground="white",
        )
        style.configure(
            "Green.Horizontal.TProgressbar",
            troughcolor="#e2e8f0",
            background="#16a34a",
        )
        style.configure(
            "Red.Horizontal.TProgressbar",
            troughcolor="#fee2e2",
            background="#dc2626",
        )

    def build_sidebar(self):
        sidebar = tk.Frame(self, bg="#0f172a", width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="PAISA PULSE",
            bg="#0f172a",
            fg="#38bdf8",
            font=("Segoe UI", 15, "bold"),
            pady=18,
        ).pack(fill="x")

        nav_buttons = [
            ("Home Dashboard", self.show_dashboard),
            ("Add Transaction", self.show_add_form),
            ("Transactions", self.show_transactions),
            ("Monthly Budget", self.show_budget),
            ("Reports & Analytics", self.show_reports),
            ("Visual Charts", self.show_charts),
        ]
        for label, cmd in nav_buttons:
            tk.Button(
                sidebar,
                text=label,
                command=cmd,
                anchor="w",
                padx=18,
                pady=10,
                bg="#0f172a",
                fg="#e2e8f0",
                activebackground="#2563eb",
                activeforeground="white",
                bd=0,
                cursor="hand2",
                font=("Segoe UI", 10, "bold"),
            ).pack(fill="x", padx=10, pady=3)

    def clear_content(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

    def on_close(self):
        plt.close("all")
        self.db.conn.close()
        self.destroy()

    # ==========================================================================
    # STEP 14: Home Dashboard Frame (KPI Cards & Recent Activity Table)
    # ==========================================================================
    def show_dashboard(self):
        self.clear_content()
        tk.Label(
            self.content_area,
            text="Financial Overview Dashboard",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w", padx=20, pady=15)

        kpis = self.db.get_kpis()
        cards_frame = tk.Frame(self.content_area, bg="#f8fafc")
        cards_frame.pack(fill="x", padx=20, pady=5)

        card_specs = [
            ("Total Income", f"Rs. {kpis['income']:,.2f}", "#10b981"),
            ("Total Expenses", f"Rs. {kpis['expense']:,.2f}", "#ef4444"),
            ("Net Savings", f"Rs. {kpis['savings']:,.2f}", "#2563eb"),
            ("Savings Rate", f"{kpis['rate']:.1f}%", "#f59e0b"),
        ]
        for title, val, color in card_specs:
            card = tk.Frame(cards_frame, bg="white", bd=1, relief="solid")
            card.pack(side="left", expand=True, fill="both", padx=6)
            tk.Frame(card, bg=color, height=5).pack(fill="x")
            tk.Label(
                card,
                text=title,
                bg="white",
                fg="#64748b",
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", padx=12, pady=(10, 2))
            tk.Label(
                card,
                text=val,
                bg="white",
                fg="#0f172a",
                font=("Segoe UI", 15, "bold"),
            ).pack(anchor="w", padx=12, pady=(0, 12))

        # Over-Budget Banner on Dashboard (Nov 2026)
        b_df = self.db.budget_vs_actual("2026-11")
        over = b_df[b_df["status"] == "OVER BUDGET"]
        if not over.empty:
            alerts = [
                f"{r['category']} (Rs. {r['spent']:,.0f} / Rs. {r['budget']:,.0f})"
                for _, r in over.iterrows()
            ]
            tk.Label(
                self.content_area,
                bg="#fee2e2",
                fg="#991b1b",
                text="Budget Alert (Nov 2026): Exceeded limit in " + ", ".join(alerts),
                font=("Segoe UI", 10, "bold"),
                pady=8,
            ).pack(fill="x", padx=20, pady=(12, 0))

        # Recent Transactions Table on Home Screen
        tk.Label(
            self.content_area,
            text="Recent Transactions",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w", padx=20, pady=(16, 6))

        cols = ("Date", "Type", "Category", "Description", "Amount", "Mode")
        tree = ttk.Treeview(self.content_area, columns=cols, show="headings", height=10)
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=130)
        tree.pack(fill="both", expand=True, padx=20, pady=(0, 18))

        df = self.db.fetch_transactions().head(10)
        for _, r in df.iterrows():
            tree.insert(
                "",
                "end",
                values=(
                    r["t_date"],
                    r["t_type"],
                    r["category"],
                    r["description"],
                    f"Rs. {r['amount']:,.2f}",
                    r["pay_mode"],
                ),
            )

    # ==========================================================================
    # STEP 15: Add New Income / Expense Form with Validation
    # ==========================================================================
    def show_add_form(self):
        self.clear_content()
        tk.Label(
            self.content_area,
            text="Add New Transaction",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w", padx=20, pady=15)

        form = tk.Frame(
            self.content_area, bg="white", padx=24, pady=20, bd=1, relief="solid"
        )
        form.pack(fill="x", padx=20)
        form.columnconfigure(1, weight=1)

        t_type = tk.StringVar(value="Expense")
        t_date = tk.StringVar(value=str(date.today()))
        cat_var = tk.StringVar(value="Food")
        desc_var = tk.StringVar()
        amt_var = tk.StringVar()
        mode_var = tk.StringVar(value="UPI")

        fields = [
            (
                "Type (Income/Expense):",
                ttk.Combobox(
                    form,
                    textvariable=t_type,
                    values=["Income", "Expense"],
                    state="readonly",
                ),
            ),
            ("Date (YYYY-MM-DD):", ttk.Entry(form, textvariable=t_date)),
            (
                "Category:",
                ttk.Combobox(
                    form,
                    textvariable=cat_var,
                    values=[
                        "Salary", "Freelance", "Rent", "Groceries", "Food",
                        "Transport", "Bills", "Shopping", "Entertainment",
                        "Health", "Education",
                    ],
                ),
            ),
            ("Description:", ttk.Entry(form, textvariable=desc_var)),
            ("Amount (Rs.):", ttk.Entry(form, textvariable=amt_var)),
            (
                "Payment Mode:",
                ttk.Combobox(
                    form,
                    textvariable=mode_var,
                    values=["UPI", "Card", "Bank", "Cash"],
                    state="readonly",
                ),
            ),
        ]

        for idx, (lbl, widget) in enumerate(fields):
            tk.Label(
                form, text=lbl, bg="white", font=("Segoe UI", 10, "bold")
            ).grid(row=idx, column=0, sticky="w", pady=7, padx=8)
            widget.grid(row=idx, column=1, sticky="ew", pady=7, padx=8)

        def clear_form():
            t_type.set("Expense")
            t_date.set(str(date.today()))
            cat_var.set("Food")
            desc_var.set("")
            amt_var.set("")
            mode_var.set("UPI")

        def save_record():
            try:
                amount = float(amt_var.get())
                if amount <= 0:
                    raise ValueError
                if not t_date.get().strip():
                    raise ValueError
                self.db.add_transaction(
                    t_date.get().strip(),
                    t_type.get(),
                    cat_var.get().strip(),
                    desc_var.get().strip(),
                    amount,
                    mode_var.get(),
                )
                messagebox.showinfo("Saved", "Transaction saved successfully!")
                self.show_dashboard()
            except ValueError:
                messagebox.showerror(
                    "Invalid Input",
                    "Enter a valid date and positive numeric amount.",
                )

        btn_row = tk.Frame(form, bg="white")
        btn_row.grid(row=6, column=1, sticky="e", pady=12)
        tk.Button(
            btn_row,
            text="Clear Form",
            command=clear_form,
            bg="#e2e8f0",
            fg="#0f172a",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=8,
            bd=0,
        ).pack(side="left", padx=6)
        tk.Button(
            btn_row,
            text="Save Transaction",
            command=save_record,
            bg="#2563eb",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            padx=18,
            pady=8,
            bd=0,
        ).pack(side="left")

    # ==========================================================================
    # STEP 16: Transaction History with Search, Filter, Delete & CSV Export
    # ==========================================================================
    def show_transactions(self):
        self.clear_content()
        header = tk.Frame(self.content_area, bg="#f8fafc")
        header.pack(fill="x", padx=20, pady=14)
        tk.Label(
            header,
            text="Transaction History",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 18, "bold"),
        ).pack(side="left")

        def export_csv():
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
            )
            if path:
                n = self.db.export_to_csv(path)
                messagebox.showinfo("Exported", f"{n} records exported to CSV!")

        tk.Button(
            header,
            text="Export CSV",
            command=export_csv,
            bg="#10b981",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=6,
            bd=0,
        ).pack(side="right")

        # Filter Bar
        fbar = tk.Frame(self.content_area, bg="#f8fafc")
        fbar.pack(fill="x", padx=20, pady=4)
        search_var = tk.StringVar()
        type_var = tk.StringVar(value="All")
        ttk.Entry(fbar, textvariable=search_var, width=30).pack(side="left", padx=4)
        ttk.Combobox(
            fbar,
            textvariable=type_var,
            values=["All", "Income", "Expense"],
            width=12,
            state="readonly",
        ).pack(side="left", padx=6)

        cols = ("ID", "Date", "Type", "Category", "Description", "Amount", "Mode")
        tree = ttk.Treeview(self.content_area, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=110)
        tree.pack(fill="both", expand=True, padx=20, pady=10)

        def load_rows():
            tree.delete(*tree.get_children())
            df = self.db.fetch_transactions(search_var.get(), type_var.get())
            for _, r in df.iterrows():
                tree.insert(
                    "",
                    "end",
                    values=(
                        r["id"],
                        r["t_date"],
                        r["t_type"],
                        r["category"],
                        r["description"],
                        f"{r['amount']:,.2f}",
                        r["pay_mode"],
                    ),
                )

        def delete_selected():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning(
                    "No Selection", "Please select a transaction row to delete."
                )
                return
            txn_id = tree.item(selected[0])["values"][0]
            if messagebox.askyesno(
                "Confirm Delete", f"Delete transaction ID #{txn_id}?"
            ):
                self.db.delete_transaction(txn_id)
                load_rows()

        ttk.Button(fbar, text="Apply Filter", command=load_rows).pack(
            side="left", padx=4
        )
        tk.Button(
            fbar,
            text="Delete Selected",
            command=delete_selected,
            bg="#ef4444",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
            bd=0,
        ).pack(side="right")

        load_rows()

    # ==========================================================================
    # REPORTS SCREEN (Linked from Sidebar in Step 13 / Output 5)
    # ==========================================================================
    def show_reports(self):
        self.clear_content()
        tk.Label(
            self.content_area,
            text="Reports & Analytics",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w", padx=20, pady=14)

        # 1. Monthly Income, Expense & Net Savings
        tk.Label(
            self.content_area,
            text="1. Monthly Income, Expense & Net Savings",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", padx=20, pady=(4, 6))

        m_cols = ("Month", "Income", "Expense", "Net Savings", "Savings Rate")
        m_tree = ttk.Treeview(
            self.content_area, columns=m_cols, show="headings", height=5
        )
        for c in m_cols:
            m_tree.heading(c, text=c)
            m_tree.column(c, width=140)
        m_tree.pack(fill="x", padx=20, pady=(0, 14))

        for _, r in self.db.monthly_summary().iterrows():
            m_tree.insert(
                "",
                "end",
                values=(
                    r["month"],
                    f"Rs. {r['income']:,.2f}",
                    f"Rs. {r['expense']:,.2f}",
                    f"Rs. {r['savings']:,.2f}",
                    f"{r['rate']:.1f}%",
                ),
            )

        # 2. Category-wise Expense Distribution
        tk.Label(
            self.content_area,
            text="2. Category-wise Expense Distribution",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", padx=20, pady=(4, 6))

        c_cols = ("Category", "Txns", "Total Spent", "Share (%)")
        c_tree = ttk.Treeview(
            self.content_area, columns=c_cols, show="headings", height=9
        )
        for c in c_cols:
            c_tree.heading(c, text=c)
            c_tree.column(c, width=160)
        c_tree.pack(fill="both", expand=True, padx=20, pady=(0, 18))

        for _, r in self.db.category_report().iterrows():
            c_tree.insert(
                "",
                "end",
                values=(
                    r["category"],
                    int(r["txns"]),
                    f"Rs. {r['total']:,.2f}",
                    f"{r['percent']:.1f}%",
                ),
            )

    # ==========================================================================
    # STEP 17: Budget Manager, Embedded Charts Hub & Application Entry Point
    # ==========================================================================
    def show_budget(self):
        self.clear_content()
        tk.Label(
            self.content_area,
            text="Monthly Budget Manager (Nov 2026)",
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w", padx=20, pady=14)

        df = self.db.budget_vs_actual("2026-11")
        over = df[df["status"] == "OVER BUDGET"]["category"].tolist()
        if over:
            tk.Label(
                self.content_area,
                bg="#fee2e2",
                fg="#991b1b",
                text=f"Alert! Over budget in: {', '.join(over)}",
                font=("Segoe UI", 10, "bold"),
                pady=8,
            ).pack(fill="x", padx=20, pady=(0, 8))

        for _, r in df.iterrows():
            row = tk.Frame(self.content_area, bg="white", padx=12, pady=6)
            row.pack(fill="x", padx=20, pady=3)

            tk.Label(
                row,
                text=f"{r['category']} : Rs. {r['spent']:,.0f} / Rs. {r['budget']:,.0f}",
                bg="white",
                width=34,
                anchor="w",
                font=("Segoe UI", 10),
            ).pack(side="left")

            is_over = r["status"] == "OVER BUDGET"
            pb_style = (
                "Red.Horizontal.TProgressbar"
                if is_over
                else "Green.Horizontal.TProgressbar"
            )
            pb = ttk.Progressbar(
                row,
                length=240,
                value=min(r["used_pct"], 100),
                style=pb_style,
            )
            pb.pack(side="left", padx=10)

            status_text = (
                f"OVER BUDGET ({r['used_pct']:.0f}%)"
                if is_over
                else f"OK ({r['used_pct']:.0f}%)"
            )
            tk.Label(
                row,
                text=status_text,
                bg="white",
                font=("Segoe UI", 10, "bold"),
                fg="#dc2626" if is_over else "#16a34a",
            ).pack(side="right")

    def show_charts(self):
        self.clear_content()
        plt.close("all")

        nb = ttk.Notebook(self.content_area)
        nb.pack(fill="both", expand=True, padx=16, pady=14)

        charts = [
            ("Expense Pie", build_pie_figure(self.db)),
            ("Monthly Bar", build_monthly_bar_figure(self.db)),
            ("Budget vs Actual", build_budget_barh_figure(self.db)),
            ("Savings Growth", build_savings_line_figure(self.db)),
        ]
        for title, fig in charts:
            tab = tk.Frame(nb, bg="white")
            nb.add(tab, text=title)
            canvas = FigureCanvasTkAgg(fig, master=tab)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)


if __name__ == "__main__":
    app = FinanceTrackerApp()
    app.mainloop()