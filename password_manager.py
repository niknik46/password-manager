#!/usr/bin/env python3
"""
Password Strength Checker & Manager v1.0
Complete password management tool with encryption
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import bcrypt
import secrets
import string
import hashlib
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import pyperclip
import re
import requests
from datetime import datetime

class PasswordManager:
    def __init__(self, master_password):
        self.master_password = master_password
        self.key = self._derive_key(master_password)
        self.cipher = Fernet(self.key)
        self.init_database()
    
    def _derive_key(self, password):
        salt = b'password_manager_salt_2025'
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100_000,)
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def init_database(self):
        conn = sqlite3.connect('passwords.db')
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS passwords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            website TEXT NOT NULL, username TEXT NOT NULL, password TEXT NOT NULL,
            notes TEXT, created_at TEXT, updated_at TEXT)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS master (
            id INTEGER PRIMARY KEY, password_hash TEXT NOT NULL)''')
        conn.commit()
        conn.close()
    
    def encrypt_password(self, password):
        return self.cipher.encrypt(password.encode()).decode()
    
    def decrypt_password(self, encrypted_password):
        try:
            return self.cipher.decrypt(encrypted_password.encode()).decode()
        except:
               return None
    
    def add_password(self, website, username, password, notes=""):
        conn = sqlite3.connect('passwords.db')
        cursor = conn.cursor()
        encrypted_pwd = self.encrypt_password(password)
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('INSERT INTO passwords (website, username, password, notes, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)',
                      (website, username, encrypted_pwd, notes, timestamp, timestamp))
        conn.commit()
        conn.close()
    
    def get_all_passwords(self):
        conn = sqlite3.connect('passwords.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM passwords ORDER BY website')
        results = cursor.fetchall()
        conn.close()
        return results
    
    def delete_password(self, password_id):
        conn = sqlite3.connect('passwords.db')
        cursor = conn.cursor()
        cursor.execute('DELETE FROM passwords WHERE id = ?', (password_id,))
        conn.commit()
        conn.close()

class PasswordStrengthChecker:
    @staticmethod
    def check_strength(password):
        if not password:
            return {'score': 0, 'strength': 'VERY WEAK', 'color': '#ff0000', 'checks': {}}
        
        score = 0
        checks = {}
        length = len(password)
        
        checks['length'] = length >= 12
        if length >= 8: score += 20
        if length >= 12: score += 10
        if length >= 16: score += 10
        
        checks['uppercase'] = bool(re.search(r'[A-Z]', password))
        checks['lowercase'] = bool(re.search(r'[a-z]', password))
        checks['numbers'] = bool(re.search(r'[0-9]', password))
        checks['symbols'] = bool(re.search(r'[!@#$%^&*(),.?":{}|<>]', password))
        
        if checks['uppercase']: score += 15
        if checks['lowercase']: score += 15
        if checks['numbers']: score += 15
        if checks['symbols']: score += 15
        
        common_patterns = ['123', 'abc', 'qwerty', 'password', '111', '000']
        checks['no_common'] = not any(pattern in password.lower() for pattern in common_patterns)
        if not checks['no_common']: score -= 20
        
        if score >= 80: strength, color = 'VERY STRONG', '#00ff00'
        elif score >= 60: strength, color = 'STRONG', '#90ee90'
        elif score >= 40: strength, color = 'MEDIUM', '#ffaa00'
        elif score >= 20: strength, color = 'WEAK', '#ff6600'
        else: strength, color = 'VERY WEAK', '#ff0000'
        
        return {'score': max(0, min(100, score)), 'strength': strength, 'color': color, 'checks': checks, 'length': length}
    
    @staticmethod
    def check_breach(password):
        try:
            sha1_hash = hashlib.sha1(password.encode()).hexdigest().upper()
            prefix, suffix = sha1_hash[:5], sha1_hash[5:]
            response = requests.get(f"https://api.pwnedpasswords.com/range/{prefix}", timeout=5)
            if response.status_code == 200:
                for h in response.text.split('\r\n'):
                    hash_suffix, count = h.split(':')
                    if hash_suffix == suffix:
                        return True, int(count)
                return False, 0
            return None, 0
        except:
            return None, 0

class PasswordGenerator:
    @staticmethod
    def generate(length=16, use_uppercase=True, use_lowercase=True, use_numbers=True, use_symbols=True):
        if length < 8: length = 8
        if length > 64: length = 64
        chars = ''
        if use_lowercase: chars += string.ascii_lowercase
        if use_uppercase: chars += string.ascii_uppercase
        if use_numbers: chars += string.digits
        if use_symbols: chars += string.punctuation
        if not chars: chars = string.ascii_letters + string.digits
        return ''.join(secrets.choice(chars) for _ in range(length))

class PasswordManagerGUI:
    def __init__(self, root, password_manager):
        self.root = root
        self.root.title("🔐 Password Manager & Checker Pro")
        self.root.geometry("900x700")
        self.root.configure(bg='#1e1e1e')
        self.pm = password_manager
        self.checker = PasswordStrengthChecker()
        self.generator = PasswordGenerator()
        self.generated_password = tk.StringVar()
        self.setup_ui()
    
    def setup_ui(self):
        header = tk.Frame(self.root, bg='#1e1e1e')
        header.pack(pady=10, fill='x')
        tk.Label(header, text="🔐 Password Manager & Checker Pro", bg='#1e1e1e', fg='#00ff88', font=('Arial', 18, 'bold')).pack()
        tk.Label(header, text="Secure Password Management with Military-Grade Encryption", bg='#1e1e1e', fg='#ffffff', font=('Arial', 10)).pack()
        
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(pady=10, padx=10, fill='both', expand=True)
        
        self.checker_tab = tk.Frame(self.notebook, bg='#2d2d2d')
        self.notebook.add(self.checker_tab, text='  🔍 Check Strength  ')
        self.setup_checker_tab()
        
        self.generator_tab = tk.Frame(self.notebook, bg='#2d2d2d')
        self.notebook.add(self.generator_tab, text='  🎲 Generate Password  ')
        self.setup_generator_tab()
        
        self.vault_tab = tk.Frame(self.notebook, bg='#2d2d2d')
        self.notebook.add(self.vault_tab, text='  🗄️ Password Vault  ')

        self.status_bar = tk.Label(
            self.root,
            text="Vault ready | All passwords encrypted",
            anchor="w",
            relief="sunken",
            padx=10
        )
        self.status_bar.pack(side="bottom", fill="x")

        self.setup_vault_tab()
        
    
    def setup_checker_tab(self):
        input_frame = tk.Frame(self.checker_tab, bg='#2d2d2d')
        input_frame.pack(pady=20, padx=20, fill='x')
        tk.Label(input_frame, text="Enter Password to Check:", bg='#2d2d2d', fg='#ffffff', font=('Arial', 12, 'bold')).pack(anchor='w')

        password_frame = tk.Frame(input_frame, bg='#2d2d2d')
        password_frame.pack(fill='x', pady=10)

        self.check_password_var = tk.StringVar()
        self.check_password_var.trace_add('write', lambda *args: self.on_password_change())

        self.check_password_entry = tk.Entry(
        password_frame,
        textvariable=self.check_password_var,
        font=('Arial', 12),
        show="*"
        )
        self.check_password_entry.pack(side='left', padx=(0, 10), fill='x', expand=True)

        self.show_password_btn = tk.Button(
        password_frame,
        text="👁️ Show",
        command=self.toggle_password_visibility,
        bg='#444444',
        fg='white'
        )
        self.show_password_btn.pack(side='left')
        
        strength_frame = tk.Frame(self.checker_tab, bg='#2d2d2d')
        strength_frame.pack(pady=10, padx=20, fill='x')
        tk.Label(strength_frame, text="Password Strength:", bg='#2d2d2d', fg='#ffffff', font=('Arial', 11, 'bold')).pack(anchor='w')
        self.strength_bar = ttk.Progressbar(strength_frame, length=800, mode='determinate')
        self.strength_bar.pack(fill='x', pady=5)
        self.strength_label = tk.Label(strength_frame, text="Enter password to check", bg='#2d2d2d', fg='#888888', font=('Arial', 14, 'bold'))
        self.strength_label.pack(pady=5)
        
        criteria_frame = tk.Frame(self.checker_tab, bg='#2d2d2d')
        criteria_frame.pack(pady=10, padx=20, fill='both', expand=True)
        tk.Label(criteria_frame, text="Security Criteria:", bg='#2d2d2d', fg='#ffffff', font=('Arial', 11, 'bold')).pack(anchor='w')
        
        self.criteria_labels = {}
        criteria = [('length', '✓ At least 12 characters'), ('uppercase', '✓ Contains uppercase letters (A-Z)'),
                   ('lowercase', '✓ Contains lowercase letters (a-z)'), ('numbers', '✓ Contains numbers (0-9)'),
                   ('symbols', '✓ Contains special characters (!@#$...)'), ('no_common', '✓ No common patterns (123, abc, etc)')]
        for key, text in criteria:
            label = tk.Label(criteria_frame, text=text, bg='#2d2d2d', fg='#888888', font=('Arial', 10), anchor='w')
            label.pack(anchor='w', pady=2)
            self.criteria_labels[key] = label
        
        self.breach_label = tk.Label(criteria_frame, text="", bg='#2d2d2d', fg='#888888', font=('Arial', 10, 'bold'))
        self.breach_label.pack(anchor='w', pady=10)
        tk.Button(criteria_frame, text="🔍 Check if Password Breached", command=self.check_breach, bg='#ff6b35', fg='#ffffff', font=('Arial', 10, 'bold')).pack(pady=10)
    
    def setup_generator_tab(self):
        gen_frame = tk.Frame(self.generator_tab, bg='#2d2d2d')
        gen_frame.pack(pady=20, padx=20, fill='both', expand=True)
        tk.Label(gen_frame, text="Generate Strong Password", bg='#2d2d2d', fg='#ffffff', font=('Arial', 12, 'bold')).pack(anchor='w', pady=10)
        
        length_frame = tk.Frame(gen_frame, bg='#2d2d2d')
        length_frame.pack(fill='x', pady=10)
        tk.Label(length_frame, text="Length:", bg='#2d2d2d', fg='#ffffff').pack(side='left')
        self.length_var = tk.IntVar(value=16)
        self.length_label = tk.Label(length_frame, text="16", bg='#2d2d2d', fg='#00ff88', font=('Arial', 12, 'bold'), width=3)
        self.length_label.pack(side='right')
        tk.Scale(length_frame, from_=8, to=64, orient='horizontal', variable=self.length_var, bg='#2d2d2d', fg='#ffffff',
                command=lambda v: self.length_label.config(text=str(v)), length=600).pack(side='left', fill='x', expand=True, padx=10)
        
        options_frame = tk.Frame(gen_frame, bg='#2d2d2d')
        options_frame.pack(fill='x', pady=10)
        tk.Label(options_frame, text="Include:", bg='#2d2d2d', fg='#ffffff').pack(anchor='w')
        self.use_uppercase = tk.BooleanVar(value=True)
        self.use_lowercase = tk.BooleanVar(value=True)
        self.use_numbers = tk.BooleanVar(value=True)
        self.use_symbols = tk.BooleanVar(value=True)
        tk.Checkbutton(options_frame, text="Uppercase (A-Z)", variable=self.use_uppercase, bg='#2d2d2d', fg='#ffffff', selectcolor='#0d7377').pack(anchor='w')
        tk.Checkbutton(options_frame, text="Lowercase (a-z)", variable=self.use_lowercase, bg='#2d2d2d', fg='#ffffff', selectcolor='#0d7377').pack(anchor='w')
        tk.Checkbutton(options_frame, text="Numbers (0-9)", variable=self.use_numbers, bg='#2d2d2d', fg='#ffffff', selectcolor='#0d7377').pack(anchor='w')
        tk.Checkbutton(options_frame, text="Symbols (!@#$%...)", variable=self.use_symbols, bg='#2d2d2d', fg='#ffffff', selectcolor='#0d7377').pack(anchor='w')
        
        tk.Button(gen_frame, text="🎲 Generate Password", command=self.generate_password, bg='#00ff88', fg='#000000', font=('Arial', 12, 'bold'), height=2).pack(pady=20, fill='x')
        
        result_frame = tk.Frame(gen_frame, bg='#3d3d3d', relief='solid', borderwidth=2)
        result_frame.pack(fill='x', pady=10)
        tk.Label(result_frame, text="Generated Password:", bg='#3d3d3d', fg='#ffffff', font=('Arial', 10)).pack(anchor='w', padx=10, pady=5)
        
        self.generated_entry = tk.Entry(
            result_frame,
            textvariable=self.generated_password,
            font=('Courier', 14, 'bold'),
            fg='#00ff88',
            bg='#2d2d2d',
            justify='center'
        )
        self.generated_entry.pack(fill='x', padx=10, pady=8)  # ⭐ INI YANG KURANG
        
        btn_frame = tk.Frame(result_frame, bg='#3d3d3d')
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="📋 Copy", command=self.copy_generated, bg='#0d7377', fg='#ffffff', width=15).pack(side='left', padx=5)
        tk.Button(btn_frame, text="💾 Save to Vault", command=self.save_generated, bg='#ff6b35', fg='#ffffff', width=15).pack(side='left', padx=5)
    
    def setup_vault_tab(self):
        vault_frame = tk.Frame(self.vault_tab, bg='#2d2d2d')
        vault_frame.pack(pady=10, padx=10, fill='both', expand=True)
        
        header_frame = tk.Frame(vault_frame, bg='#2d2d2d')
        header_frame.pack(fill='x', pady=10)
        tk.Label(header_frame, text="🗄️ Password Vault (Encrypted)", bg='#2d2d2d', fg='#ffffff', font=('Arial', 12, 'bold')).pack(side='left')
        tk.Button(header_frame, text="➕ Add Password", command=self.add_password_dialog, bg='#00ff88', fg='#000000', font=('Arial', 10, 'bold')).pack(side='right')
        
        tree_frame = tk.Frame(vault_frame, bg='#2d2d2d')
        tree_frame.pack(fill='both', expand=True)
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side='right', fill='y')
        self.password_tree = ttk.Treeview(tree_frame, columns=('Website', 'Username', 'Created'), show='headings', yscrollcommand=scrollbar.set)
        self.password_tree.heading('Website', text='Website/App')
        self.password_tree.heading('Username', text='Username')
        self.password_tree.heading('Created', text='Created')
        self.password_tree.column('Website', width=250)
        self.password_tree.column('Username', width=200)
        self.password_tree.column('Created', width=150)
        self.password_tree.pack(fill='both', expand=True)
        scrollbar.config(command=self.password_tree.yview)
        
        btn_frame = tk.Frame(vault_frame, bg='#2d2d2d')
        btn_frame.pack(fill='x', pady=10)
        tk.Button(btn_frame, text="👁️ View", command=self.view_password, bg='#0d7377', fg='#ffffff', width=12).pack(side='left', padx=5)
        tk.Button(btn_frame, text="📋 Copy", command=self.copy_password, bg='#0d7377', fg='#ffffff', width=12).pack(side='left', padx=5)
        tk.Button(btn_frame, text="🗑️ Delete", command=self.delete_password, bg='#ff4444', fg='#ffffff', width=12).pack(side='left', padx=5)
        tk.Button(btn_frame, text="🔄 Refresh", command=self.refresh_vault, bg='#888888', fg='#ffffff', width=12).pack(side='left', padx=5)
        
        self.refresh_vault()
    
    def on_password_change(self):
        password = self.check_password_var.get()
        result = self.checker.check_strength(password)
        self.strength_bar['value'] = result['score']
        self.strength_label.config(text=f"{result['score']}% - {result['strength']}", fg=result['color'])
        for key, label in self.criteria_labels.items():
            if key in result['checks']:
                label.config(fg='#00ff88' if result['checks'][key] else '#ff6666')
    
    def toggle_password_visibility(self):
        if self.check_password_entry.cget('show') == '•':
            self.check_password_entry.config(show='')
            self.show_password_btn.config(text='👁️ Hide')
        else:
            self.check_password_entry.config(show='•')
            self.show_password_btn.config(text='👁️ Show')
    
    def check_breach(self):
        password = self.check_password_entry.get().strip()

        if not password:
            messagebox.showwarning("No Password", "Enter a password first")
            return

        self.breach_label.config(
            text="🔍 Checking breach database...",
            fg="#ffaa00"
        )
        self.root.update_idletasks()

        is_breached, count = self.checker.check_breach(password)

        if is_breached is None:
            self.breach_label.config(
                text="⚠️ Could not check breach database (network error)",
                fg="#ffaa00"
            )
        elif is_breached:
            self.breach_label.config(
                text=f"🚨 WARNING: Password found in {count:,} data breaches!",
                fg="#ff0000"
            )
            messagebox.showwarning(
                "Breached Password",
                f"This password has been exposed in {count:,} data breaches!"
            )
        else:
            self.breach_label.config(
                text="✅ Password not found in breach databases",
                fg="#00ff88"
            )

    def generate_password(self):
        password = self.generator.generate(
            self.length_var.get(),
            self.use_uppercase.get(),
            self.use_lowercase.get(),
            self.use_numbers.get(),
            self.use_symbols.get()
        )

        # ⬇️ BUKA ENTRY
        self.generated_entry.config(state='normal')

        # ⬇️ SET PASSWORD
        self.generated_password.set(password)

        # ⬇️ KUNCI LAGI
        self.generated_entry.config(state='readonly')

        self.status_bar.config(
            text=f"Generated {len(password)}-character password"
        )

    def copy_generated(self):
        password = self.generated_password.get()
        if password:
            pyperclip.copy(password)
            messagebox.showinfo("Copied", "Password copied to clipboard!")
        else:
            messagebox.showwarning("No Password", "Generate a password first")
    
    def save_generated(self):
        password = self.generated_password.get()
        if not password:
            messagebox.showwarning("No Password", "Generate a password first")
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Save Password")
        dialog.geometry("400x250")
        dialog.configure(bg='#2d2d2d')
        tk.Label(dialog, text="Website/App:", bg='#2d2d2d', fg='#ffffff').pack(pady=5)
        website_entry = tk.Entry(dialog, width=40)
        website_entry.pack(pady=5)
        tk.Label(dialog, text="Username:", bg='#2d2d2d', fg='#ffffff').pack(pady=5)
        username_entry = tk.Entry(dialog, width=40)
        username_entry.pack(pady=5)
        tk.Label(dialog, text="Notes (optional):", bg='#2d2d2d', fg='#ffffff').pack(pady=5)
        notes_entry = tk.Entry(dialog, width=40)
        notes_entry.pack(pady=5)
        def save():
            if not website_entry.get().strip() or not username_entry.get().strip():
                messagebox.showerror("Error", "Website and username required")
                return
            self.pm.add_password(website_entry.get().strip(), username_entry.get().strip(), password, notes_entry.get().strip())
            messagebox.showinfo("Success", "Password saved to vault!")
            dialog.destroy()
            self.refresh_vault()
        tk.Button(dialog, text="💾 Save", command=save, bg='#00ff88', fg='#000000', font=('Arial', 10, 'bold')).pack(pady=20)
    
    def add_password_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Password")
        dialog.geometry("400x350")
        dialog.configure(bg='#2d2d2d')
        tk.Label(dialog, text="Website/App:", bg='#2d2d2d', fg='#ffffff').pack(pady=5)
        website_entry = tk.Entry(dialog, width=40)
        website_entry.pack(pady=5)
        tk.Label(dialog, text="Username:", bg='#2d2d2d', fg='#ffffff').pack(pady=5)
        username_entry = tk.Entry(dialog, width=40)
        username_entry.pack(pady=5)
        tk.Label(dialog, text="Password:", bg='#2d2d2d', fg='#ffffff').pack(pady=5)
        password_entry = tk.Entry(dialog, width=40, show='•')
        password_entry.pack(pady=5)
        tk.Label(dialog, text="Notes:", bg='#2d2d2d', fg='#ffffff').pack(pady=5)
        notes_entry = tk.Entry(dialog, width=40)
        notes_entry.pack(pady=5)
        def save():
            if not website_entry.get().strip() or not username_entry.get().strip() or not password_entry.get().strip():
                messagebox.showerror("Error", "All fields required except notes")
                return
            self.pm.add_password(website_entry.get().strip(), username_entry.get().strip(), password_entry.get().strip(), notes_entry.get().strip())
            messagebox.showinfo("Success", "Password saved!")
            dialog.destroy()
            self.refresh_vault()
        tk.Button(dialog, text="💾 Save", command=save, bg='#00ff88', fg='#000000', font=('Arial', 10, 'bold')).pack(pady=20)
    
    def refresh_vault(self):
        for item in self.password_tree.get_children():
            self.password_tree.delete(item)
        passwords = self.pm.get_all_passwords()
        for pwd in passwords:
            self.password_tree.insert('', 'end', values=(pwd[1], pwd[2], pwd[5]), tags=(pwd[0],))
        self.status_bar.config(text=f"Vault: {len(passwords)} passwords stored (encrypted)")
    
    def view_password(self):
        selection = self.password_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Select a password first")
            return
        pwd_id = self.password_tree.item(selection[0])['tags'][0]
        for pwd in self.pm.get_all_passwords():
            if pwd[0] == pwd_id:
                decrypted_pwd = self.pm.decrypt_password(pwd[3])
                dialog = tk.Toplevel(self.root)
                dialog.title(f"Password: {pwd[1]}")
                dialog.geometry("450x300")
                dialog.configure(bg='#2d2d2d')
                info_text = f"\nWebsite: {pwd[1]}\nUsername: {pwd[2]}\nPassword: {decrypted_pwd}\nNotes: {pwd[4] or 'N/A'}\n\nCreated: {pwd[5]}\nUpdated: {pwd[6]}\n"
                text_widget = tk.Text(dialog, bg='#3d3d3d', fg='#00ff88', font=('Courier', 10), wrap='word')
                text_widget.pack(fill='both', expand=True, padx=10, pady=10)
                text_widget.insert('1.0', info_text)
                text_widget.config(state='disabled')
                tk.Button(dialog, text="Close", command=dialog.destroy, bg='#888888', fg='#ffffff').pack(pady=10)
                return
    
    def copy_password(self):
        selection = self.password_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Select a password first")
            return
        pwd_id = self.password_tree.item(selection[0])['tags'][0]
        for pwd in self.pm.get_all_passwords():
            if pwd[0] == pwd_id:
                decrypted_pwd = self.pm.decrypt_password(pwd[3])
                pyperclip.copy(decrypted_pwd)
                messagebox.showinfo("Copied", "Password copied to clipboard!")
                return
    
    def delete_password(self):
        selection = self.password_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Select a password first")
            return
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this password?"):
            pwd_id = self.password_tree.item(selection[0])['tags'][0]
            self.pm.delete_password(pwd_id)
            messagebox.showinfo("Deleted", "Password deleted")
            self.refresh_vault()

def setup_master_password(db_name="passwords.db"):
    """
    Setup atau verifikasi master password.
    - Jika belum ada: minta buat master password baru
    - Jika sudah ada: minta verifikasi
    Return: master_password (string) atau None jika gagal
    """

    # ---------- DB & TABLE ----------
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS master (
            id INTEGER PRIMARY KEY,
            password_hash TEXT NOT NULL
        )
    """)
    conn.commit()

    # ---------- CHECK EXISTING MASTER ----------
    cursor.execute("SELECT password_hash FROM master WHERE id = 1")
    row = cursor.fetchone()

    root = tk.Tk()
    root.withdraw()

    # ================= CREATE MASTER =================
    if row is None:
        password = simpledialog.askstring(
            "Create Master Password",
            "Create a strong master password (min 8 characters):",
            show="*"
        )

        if not password or len(password) < 8:
            messagebox.showerror(
                "Error",
                "Master password must be at least 8 characters."
            )
            conn.close()
            return None

        confirm = simpledialog.askstring(
            "Confirm Master Password",
            "Confirm master password:",
            show="*"
        )

        if password != confirm:
            messagebox.showerror(
                "Error",
                "Passwords do not match."
            )
            conn.close()
            return None

        hashed = bcrypt.hashpw(
            password.encode(),
            bcrypt.gensalt()
        ).decode()

        cursor.execute(
            "INSERT INTO master (id, password_hash) VALUES (1, ?)",
            (hashed,)
        )
        conn.commit()
        conn.close()

        messagebox.showinfo(
            "Success",
            "Master password created successfully!"
        )
        return password

    # ================= VERIFY MASTER =================
    else:
        stored_hash = row[0].encode()

        password = simpledialog.askstring(
            "Master Password",
            "Enter your master password:",
            show="*"
        )

        if not password:
            conn.close()
            return None

        if bcrypt.checkpw(password.encode(), stored_hash):
            conn.close()
            return password
        else:
            messagebox.showerror(
                "Error",
                "Incorrect master password."
            )
            conn.close()
            return None


def main():
    master_password = setup_master_password()
    if not master_password:
        return
    pm = PasswordManager(master_password)
    root = tk.Tk()
    app = PasswordManagerGUI(root, pm)
    root.mainloop()

if __name__ == "__main__":
    main()
