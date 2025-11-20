import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import csv, os, datetime, random, string

SAVED_CART_FILE = "saved_cart.csv"
ORDER_LOG_FILE = "order_log.csv"

MENU_CATEGORIES = {
    "Hot coffees": {"Americano": 15, "Cappuccino": 15, "Expresso": 15, "Turkish coffee": 16, "Arabic Coffee": 16, "Black Coffee": 13, "Caffe Latte": 16, "Caffe Mocha": 17},
    "Cold coffees": {"Ice Coffee": 16, "Iced Coffee with milk": 18, "Iced Expresso": 17, "Iced Latte": 18, "Iced Mocha": 18},
    "Hot drinks": {"Hot chocolate": 15, "White Hot Chocolate": 16.50, "Steamed Milk": 10},
    "Teas": {"Karak Chai": 2.5, "Chai Tea Latte": 15, "Black Tea": 2, "Green Tea": 7},
    "Frapp": {"Peppermint Mocha": 15, "Pumpkin spice": 15, "Cookie Crumble": 16, "Java Chip": 18},
    "Snacks": {"Pancakes": 15, "Donut": 8, "Bagel": 10, "Coffee cake": 10, "Pop Tart": 6.5, "Cookies": 5, "Banana Bread": 8, "Muffin": 4, "Scones": 12, "Tiramisu": 10},
    "Ice cream": {"Ice Cream": 2.5, "Milk Shake": 15, "Ice Cream Sundae": 10, "Ice cream sandwich": 10}
}

CURRENCY = "Dhs"

def generate_token(length=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def generate_voucher_code(length=12):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def find_price(item_name):
    for cat in MENU_CATEGORIES.values():
        if item_name in cat:
            return float(cat[item_name])
    return 0.0

def save_cart(cart):
    with open(SAVED_CART_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item","Quantity"])
        for it, q in cart.items():
            w.writerow([it, q])

def load_cart():
    if not os.path.exists(SAVED_CART_FILE):
        return {}
    cart = {}
    with open(SAVED_CART_FILE, "r", newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            try:
                cart[row["Item"]] = int(row["Quantity"])
            except:
                pass
    return cart

def log_order(cart, subtotal, discount_rate, total, token):
    new = not os.path.exists(ORDER_LOG_FILE)
    with open(ORDER_LOG_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["Timestamp","Token","Item","Quantity","UnitPrice","Subtotal","DiscountRate","Total"])
        ts = datetime.datetime.now().isoformat()
        for item, qty in cart.items():
            unit = find_price(item)
            w.writerow([ts, token, item, qty, unit, subtotal, discount_rate, total])

class Order:
    def __init__(self, initial_cart=None):
        self.cart = initial_cart or {}
        self.token = generate_token()
        self.voucher_code = None
        self.voucher_redeemed = False

    def add_item(self, name, qty=1):
        if qty <= 0: return
        self.cart[name] = self.cart.get(name, 0) + qty

    def remove_item(self, name):
        if name in self.cart: del self.cart[name]

    def update_qty(self, name, qty):
        if qty <= 0: self.remove_item(name)
        else: self.cart[name] = qty

    def subtotal(self):
        return round(sum(find_price(it) * q for it, q in self.cart.items()), 2)

    def discount_rates(self):
        auto = 0.10 if self.subtotal() > 50 else 0.0
        voucher = 0.15 if self.voucher_redeemed else 0.0
        return auto, voucher

    def totals(self):
        sub = self.subtotal()
        auto, voucher = self.discount_rates()
        rate = voucher if voucher > 0 else auto
        disc_amt = round(sub * rate, 2)
        total = round(sub - disc_amt, 2)
        return {"subtotal": sub, "discount_rate": rate, "discount_amount": disc_amt, "total": total}

    def clear(self):
        self.cart.clear()
        self.voucher_code = None
        self.voucher_redeemed = False
        self.token = generate_token()

class NSJCafeGUI:
    def __init__(self, root):
        self.root = root
        root.title("NSJ Cafe")
        root.geometry("1000x640")
        root.minsize(900,600)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        saved = load_cart()
        self.order = Order(initial_cart=saved)
        top = ttk.Frame(root, padding=(10,6)); top.pack(side="top", fill="x")
        ttk.Label(top, text="Search menu:").pack(side="left", padx=(0,8))
        self.search_var = tk.StringVar()
        se = ttk.Entry(top, textvariable=self.search_var, width=40); se.pack(side="left"); se.bind("<KeyRelease>", self.on_search)
        ttk.Button(top, text="Clear", command=self.clear_search).pack(side="left", padx=6)
        main = ttk.Frame(root, padding=10); main.pack(fill="both", expand=True)
        left = ttk.Frame(main); left.pack(side="left", fill="both", expand=True)
        cat_frame = ttk.Frame(left); cat_frame.pack(side="top", fill="x", pady=(0,8))
        ttk.Label(cat_frame, text="Categories", font=("Segoe UI",11,"bold")).pack(anchor="w")
        self.cat_listbox = tk.Listbox(cat_frame, height=6, exportselection=False)
        for c in MENU_CATEGORIES.keys(): self.cat_listbox.insert("end", c)
        self.cat_listbox.pack(fill="x"); self.cat_listbox.bind("<<ListboxSelect>>", self.on_category_select)
        items_frame = ttk.LabelFrame(left, text="Menu Items"); items_frame.pack(fill="both", expand=True, pady=(8,0))
        canvas = tk.Canvas(items_frame); canvas.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(items_frame, orient="vertical", command=canvas.yview); scrollbar.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scrollbar.set); canvas.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        self.items_inner = ttk.Frame(canvas); canvas.create_window((0,0), window=self.items_inner, anchor='nw')
        self.menu_item_rows = []
        right = ttk.Frame(main, width=420); right.pack(side="right", fill="y")
        ttk.Label(right, text="Cart", font=("Segoe UI",11,"bold")).pack(anchor="w", pady=(0,6))
        columns = ("Item","Qty","Unit","Line")
        self.cart_tree = ttk.Treeview(right, columns=columns, show="headings", height=18)
        for col in columns:
            self.cart_tree.heading(col, text=col)
            if col == "Item": self.cart_tree.column(col, width=200, anchor="w")
            else: self.cart_tree.column(col, width=80, anchor="center")
        self.cart_tree.pack(fill="both", expand=True)
        cart_btns = ttk.Frame(right); cart_btns.pack(fill="x", pady=6)
        ttk.Button(cart_btns, text="Remove Selected", command=self.remove_selected).pack(side="left", padx=4)
        ttk.Button(cart_btns, text="Update Qty", command=self.update_selected_qty).pack(side="left", padx=4)
        ttk.Button(cart_btns, text="Clear Cart", command=self.clear_cart).pack(side="left", padx=4)
        voucher_frame = ttk.LabelFrame(right, text="Discounts & Checkout"); voucher_frame.pack(fill="x", pady=6)
        self.voucher_label = ttk.Label(voucher_frame, text="No voucher generated"); self.voucher_label.pack(anchor="w", padx=6, pady=(4,2))
        voucher_btns = ttk.Frame(voucher_frame); voucher_btns.pack(fill="x", padx=6, pady=(0,6))
        ttk.Button(voucher_btns, text="Generate Voucher (>=60 Dhs)", command=self.generate_voucher).pack(side="left", padx=4)
        ttk.Button(voucher_btns, text="Apply Voucher", command=self.apply_voucher).pack(side="left", padx=4)
        totals_frame = ttk.Frame(right); totals_frame.pack(fill="x", pady=(4,10))
        self.subtotal_var = tk.StringVar(value="Subtotal: 0.00 " + CURRENCY)
        self.discount_var = tk.StringVar(value="Discount: 0% (0.00 " + CURRENCY + ")")
        self.total_var = tk.StringVar(value="Total: 0.00 " + CURRENCY)
        ttk.Label(totals_frame, textvariable=self.subtotal_var).pack(anchor="w")
        ttk.Label(totals_frame, textvariable=self.discount_var).pack(anchor="w")
        ttk.Label(totals_frame, textvariable=self.total_var, font=("Segoe UI",12,"bold")).pack(anchor="w", pady=(4,0))
        ops = ttk.Frame(right); ops.pack(fill="x", pady=(0,8))
        ttk.Button(ops, text="Save Cart", command=lambda: save_cart(self.order.cart)).pack(side="left", padx=4)
        ttk.Button(ops, text="Load Cart", command=self.load_cart_into_order).pack(side="left", padx=4)
        ttk.Button(right, text="Show Receipt", command=self.show_receipt).pack(fill="x", padx=6, pady=(0,6))
        ttk.Button(right, text="Checkout / Pay", command=self.checkout, style="Accent.TButton").pack(fill="x", padx=6, pady=(6,12))
        self.populate_menu(); self.refresh_cart_view()

    def populate_menu(self, filter_text=""):
        for child in self.items_inner.winfo_children(): child.destroy()
        self.menu_item_rows.clear()
        ft = filter_text.strip().lower()
        row_idx = 0
        for cat_name, items in MENU_CATEGORIES.items():
            label = ttk.Label(self.items_inner, text=cat_name, font=("Segoe UI",10,"bold"))
            label.grid(row=row_idx, column=0, sticky="w", pady=(8,2), padx=6, columnspan=4); row_idx+=1
            for item_name, price in items.items():
                if ft and ft not in item_name.lower() and ft not in cat_name.lower(): continue
                it = ttk.Label(self.items_inner, text=item_name, width=30, anchor="w")
                pr = ttk.Label(self.items_inner, text=f"{price:.2f} {CURRENCY}", width=12, anchor="e")
                qv = tk.IntVar(value=1); qs = ttk.Spinbox(self.items_inner, from_=1, to=99, textvariable=qv, width=5)
                btn = ttk.Button(self.items_inner, text="Add", command=lambda n=item_name, qv=qv: self.add_to_cart(n, qv.get()))
                it.grid(row=row_idx, column=0, sticky="w", padx=(6,4))
                pr.grid(row=row_idx, column=1, sticky="e", padx=(4,8))
                qs.grid(row=row_idx, column=2, padx=(4,8))
                btn.grid(row=row_idx, column=3, padx=(4,8))
                self.menu_item_rows.append((item_name, qv))
                row_idx+=1

    def on_search(self, event=None):
        self.populate_menu(filter_text=self.search_var.get())

    def clear_search(self):
        self.search_var.set(""); self.populate_menu()

    def on_category_select(self, event=None):
        sel = self.cat_listbox.curselection()
        if not sel: return
        cat = self.cat_listbox.get(sel[0])
        for child in self.items_inner.winfo_children(): child.destroy()
        self.menu_item_rows.clear()
        row_idx = 0
        label = ttk.Label(self.items_inner, text=cat, font=("Segoe UI",10,"bold"))
        label.grid(row=row_idx, column=0, sticky="w", pady=(8,2), padx=6, columnspan=4); row_idx+=1
        for item_name, price in MENU_CATEGORIES.get(cat, {}).items():
            it = ttk.Label(self.items_inner, text=item_name, width=30, anchor="w")
            pr = ttk.Label(self.items_inner, text=f"{price:.2f} {CURRENCY}", width=12, anchor="e")
            qv = tk.IntVar(value=1); qs = ttk.Spinbox(self.items_inner, from_=1, to=99, textvariable=qv, width=5)
            btn = ttk.Button(self.items_inner, text="Add", command=lambda n=item_name, qv=qv: self.add_to_cart(n, qv.get()))
            it.grid(row=row_idx, column=0, sticky="w", padx=(6,4))
            pr.grid(row=row_idx, column=1, sticky="e", padx=(4,8))
            qs.grid(row=row_idx, column=2, padx=(4,8))
            btn.grid(row=row_idx, column=3, padx=(4,8))
            self.menu_item_rows.append((item_name, qv))
            row_idx+=1

    def add_to_cart(self, item_name, qty):
        try: qty = int(qty)
        except: messagebox.showwarning("Quantity","Invalid quantity"); return
        if qty<=0: messagebox.showwarning("Quantity","Quantity must be >=1"); return
        self.order.add_item(item_name, qty); self.refresh_cart_view()

    def refresh_cart_view(self):
        for r in self.cart_tree.get_children(): self.cart_tree.delete(r)
        for item, qty in self.order.cart.items():
            unit = find_price(item); line = round(unit*qty,2)
            self.cart_tree.insert("", "end", values=(item, qty, f"{unit:.2f}", f"{line:.2f}"))
        t = self.order.totals()
        self.subtotal_var.set(f"Subtotal: {t['subtotal']:.2f} {CURRENCY}")
        self.discount_var.set(f"Discount: {int(t['discount_rate']*100)}% ({t['discount_amount']:.2f} {CURRENCY})")
        self.total_var.set(f"Total: {t['total']:.2f} {CURRENCY}")
        if self.order.voucher_code and not self.order.voucher_redeemed:
            self.voucher_label.config(text=f"Voucher generated: {self.order.voucher_code} (not redeemed)")
        elif self.order.voucher_code and self.order.voucher_redeemed:
            self.voucher_label.config(text=f"Voucher applied: {self.order.voucher_code} (15% used)")
        else:
            self.voucher_label.config(text="No voucher generated")

    def remove_selected(self):
        sel = self.cart_tree.selection()
        if not sel: messagebox.showinfo("Remove","Select a cart line"); return
        for s in sel:
            item = self.cart_tree.item(s, "values")[0]; self.order.remove_item(item)
        self.refresh_cart_view()

    def update_selected_qty(self):
        sel = self.cart_tree.selection()
        if not sel: messagebox.showinfo("Update","Select a cart line"); return
        s = sel[0]; item = self.cart_tree.item(s,"values")[0]; cur = int(self.cart_tree.item(s,"values")[1])
        new = simpledialog.askinteger("Update Qty", f"New quantity for {item}:", initialvalue=cur, minvalue=0)
        if new is None: return
        self.order.update_qty(item, new); self.refresh_cart_view()

    def clear_cart(self):
        if not self.order.cart: return
        if messagebox.askyesno("Clear cart","Clear all items?"):
            self.order.clear(); self.refresh_cart_view()

    def generate_voucher(self):
        if self.order.subtotal() < 60: messagebox.showinfo("Voucher","Requires subtotal >= 60 Dhs"); return
        if self.order.voucher_code: messagebox.showinfo("Voucher", f"Already generated: {self.order.voucher_code}"); return
        self.order.voucher_code = generate_voucher_code(12); messagebox.showinfo("Voucher", f"Voucher code: {self.order.voucher_code}\nUse 'Apply Voucher' to redeem."); self.refresh_cart_view()

    def apply_voucher(self):
        if not self.order.voucher_code: messagebox.showinfo("Voucher","No voucher generated"); return
        code = simpledialog.askstring("Apply voucher","Enter voucher code:")
        if not code: return
        if code.strip() == self.order.voucher_code:
            self.order.voucher_redeemed = True; messagebox.showinfo("Voucher","Voucher applied (15%)"); self.refresh_cart_view()
        else: messagebox.showerror("Voucher","Invalid code")

    def checkout(self):
        if not self.order.cart: messagebox.showwarning("Checkout","Cart is empty"); return
        t = self.order.totals()
        confirm = messagebox.askyesno("Checkout", f"Subtotal: {t['subtotal']:.2f} {CURRENCY}\nDiscount: {int(t['discount_rate']*100)}% ({t['discount_amount']:.2f} {CURRENCY})\nTotal: {t['total']:.2f} {CURRENCY}\n\nProceed to pay?")
        if not confirm: return
        log_order(self.order.cart, t['subtotal'], t['discount_rate'], t['total'], self.order.token)
        messagebox.showinfo("Paid", f"Payment successful.\nTotal paid: {t['total']:.2f} {CURRENCY}\nToken: {self.order.token}")
        self.order.clear(); save_cart(self.order.cart); self.refresh_cart_view()

    def show_receipt(self):
    
        if not self.order.cart:
            messagebox.showinfo("Empty Cart", "Add something first, chef.")
            return
    
        receipt = tk.Toplevel(self.root)
        receipt.title("Receipt")
        receipt.geometry("420x550")
        receipt.resizable(False, False)
    
        frame = ttk.Frame(receipt, padding=15)
        frame.pack(fill="both", expand=True)
    
        # café name
        title = tk.Label(
            frame,
            text="Nuville Café",
            font=("Helvetica", 18, "bold")
        )
        title.pack()
    
        subtitle = tk.Label(
            frame,
            text="Receipt",
            font=("Helvetica", 14)
        )
        subtitle.pack()
    
        ttk.Separator(frame, orient="horizontal").pack(fill="x", pady=10)
    
        # show items
        items_frame = tk.Frame(frame)
        items_frame.pack(fill="both", expand=True)
    
        for item, qty in self.order.cart.items():
            price_each = self.prices.get(item, 0)
            total = price_each * qty
            item_label = tk.Label(
                items_frame,
                text=f"{item} x{qty}   —   {total:.2f} Dhs",
                anchor="w",
                font=("Helvetica", 10)
            )
            item_label.pack(fill="x")
    
        ttk.Separator(frame, orient="horizontal").pack(fill="x", pady=10)
    
        # totals section
        subtotal = self.order.totals['subtotal']
        discount_rate = self.order.totals['discount_rate']
        discount_amt = self.order.totals['discount_amount']
        total_paid = self.order.totals['total_paid']
    
        totals_text = (
            f"Subtotal: {subtotal:.2f} Dhs\n"
            f"Discount: {discount_rate*100:.0f}% ({discount_amt:.2f} Dhs)\n"
            f"Total: {total_paid:.2f} Dhs\n"
            f"Payment: Paid"
        )
    
        totals_label = tk.Label(
            frame,
            text=totals_text,
            font=("Helvetica", 12),
            justify="left"
        )
        totals_label.pack(pady=10)
    
        ttk.Separator(frame, orient="horizontal").pack(fill="x", pady=10)
    
        close_btn = tk.Button(
            frame,
            text="Close",
            command=receipt.destroy,
            font=("Helvetica", 12)
        )
        close_btn.pack(pady=10)

    def load_cart_into_order(self):
        loaded = load_cart()
        if not loaded:
            messagebox.showinfo("Load Cart","No saved cart found")
            return
        self.order = Order(initial_cart=loaded)
        self.refresh_cart_view()

    def on_close(self):
        save_cart(self.order.cart); self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style(root)
    try: style.theme_use('clam')
    except: pass
    app = NSJCafeGUI(root)
    root.mainloop()
