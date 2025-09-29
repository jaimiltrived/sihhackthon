import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import sqlite3
import io
from fpdf import FPDF
import os
from datetime import date
from tkcalendar import Calendar
import smtplib
from email.message import EmailMessage
import shutil
import hashlib
from PIL import Image, ImageTk
import pandas as pd


# =============================================================================
#  USER CONFIGURATION - PLEASE UPDATE THESE VALUES
# =============================================================================
# Your email details for sending reports. It's recommended to use an "App Password"
# for security, especially for Gmail.
EMAIL_SENDER = "jaysantoki786@gmail.com"
EMAIL_PASSWORD = "cjyj lzxm mkkt gxry"


# =============================================================================
#  GLOBAL VARIABLES
# =============================================================================
conn = None
cursor = None
uploaded_photo_bytes = None
selected_student_id = None
pdf_output_folder = "attendance_reports"
selected_professor_id = None
selected_cc_id = None

# ------------ Database Setup ------------
def setup_database():
    """Initializes the database and creates tables if they don't exist."""
    global conn, cursor
    try:
        conn = sqlite3.connect("students.db")
        cursor = conn.cursor()

        # Create students table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                roll TEXT UNIQUE NOT NULL,
                email TEXT NOT NULL,
                sem TEXT NOT NULL,
                division TEXT,
                phone TEXT,
                address TEXT,
                photo BLOB
            )
        """)
        
        # Add new 'division' column if it doesn't exist
        try:
            cursor.execute("SELECT division FROM students")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE students ADD COLUMN division TEXT")
            conn.commit()

        # Create attendance table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER,
                lecture TEXT NOT NULL,
                professor TEXT,
                duration TEXT,
                status TEXT NOT NULL,
                date TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id)
            )
        """)
        
        # Create professors table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS professors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                email TEXT NOT NULL
            )
        """)
        
        # Create class coordinators table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS class_coordinators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                email TEXT NOT NULL
            )
        """)
        
        # Create users table for login authentication
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL
            )
        """)
            
        conn.commit()

    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to connect to the database: {e}")
        if conn:
            conn.close()
        exit()

# ------------ Password Hashing Functions ------------
def hash_password(password, salt=None):
    """
    Hashes a password using SHA-256 with a salt.
    A salt is a random value added to the password before hashing,
    making it much harder to crack passwords using rainbow tables.
    """
    if salt is None:
        salt = os.urandom(16)
    
    password_bytes = password.encode('utf-8')
    combined_bytes = salt + password_bytes
    hashed_password = hashlib.sha256(combined_bytes).hexdigest()
    
    return hashed_password, salt.hex()

def verify_password(stored_hash, stored_salt, entered_password):
    """Verifies if the entered password matches the stored hash."""
    salt_bytes = bytes.fromhex(stored_salt)
    entered_hash, _ = hash_password(entered_password, salt=salt_bytes)
    return entered_hash == stored_hash

# =============================================================================
#  Main Authentication Application
# =============================================================================

class AuthApp:
    def __init__(self, root):
        self.root = root
        self.root.title("User Authentication")
        self.root.geometry("400x450")
        self.root.configure(bg='#f0f0f0')
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Frame to hold the current view
        self.main_frame = tk.Frame(root, bg='#f0f0f0')
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Show the initial login screen
        self.show_login()
        
    def clear_frame(self):
        """Destroys all widgets in the main frame to switch views."""
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def on_closing(self):
        self.root.destroy()
        if conn:
            conn.close()

    def show_login(self):
        """Creates the Login screen UI."""
        self.clear_frame()
        tk.Label(self.main_frame, text="Login", font=("Arial", 24, "bold"), bg='#f0f0f0', fg='#2c3e50').pack(pady=20)

        tk.Label(self.main_frame, text="Username:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.login_username_entry = tk.Entry(self.main_frame, font=("Arial", 12), width=30, bd=2, relief="solid")
        self.login_username_entry.pack(pady=5)
        
        tk.Label(self.main_frame, text="Password:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.login_password_entry = tk.Entry(self.main_frame, show='*', font=("Arial", 12), width=30, bd=2, relief="solid")
        self.login_password_entry.pack(pady=5)
        
        tk.Button(self.main_frame, text="Login", font=("Arial", 14, "bold"), bg='#3498db', fg='white', 
                  width=20, relief="raised", command=self.login_user).pack(pady=20, ipady=5)

        tk.Label(self.main_frame, text="Don't have an account?", font=("Arial", 10), bg='#f0f0f0').pack(pady=(10, 0))
        tk.Button(self.main_frame, text="Register", font=("Arial", 10), bg='#f0f0f0', fg='#3498db', bd=0, 
                  command=self.show_register).pack()
                  
        tk.Button(self.main_frame, text="Forgot Password?", font=("Arial", 10), bg='#f0f0f0', fg='#e74c3c', bd=0, 
                  command=self.show_forgot_password).pack(pady=(5, 0))

    def show_register(self):
        """Creates the Registration screen UI."""
        self.clear_frame()
        tk.Label(self.main_frame, text="Register", font=("Arial", 24, "bold"), bg='#f0f0f0', fg='#2c3e50').pack(pady=20)
        
        tk.Label(self.main_frame, text="Username:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.reg_username_entry = tk.Entry(self.main_frame, font=("Arial", 12), width=30, bd=2, relief="solid")
        self.reg_username_entry.pack(pady=5)
        
        tk.Label(self.main_frame, text="Password:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.reg_password_entry = tk.Entry(self.main_frame, show='*', font=("Arial", 12), width=30, bd=2, relief="solid")
        self.reg_password_entry.pack(pady=5)
        
        tk.Label(self.main_frame, text="Confirm Password:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.reg_confirm_password_entry = tk.Entry(self.main_frame, show='*', font=("Arial", 12), width=30, bd=2, relief="solid")
        self.reg_confirm_password_entry.pack(pady=5)

        tk.Button(self.main_frame, text="Register", font=("Arial", 14, "bold"), bg='#2ecc71', fg='white', 
                  width=20, relief="raised", command=self.register_user).pack(pady=20, ipady=5)

        tk.Button(self.main_frame, text="Back to Login", font=("Arial", 10), bg='#f0f0f0', fg='#3498db', bd=0, 
                  command=self.show_login).pack()

    def show_forgot_password(self):
        """Creates the Forgot Password screen UI."""
        self.clear_frame()
        tk.Label(self.main_frame, text="Forgot Password", font=("Arial", 24, "bold"), bg='#f0f0f0', fg='#2c3e50').pack(pady=20)
        
        tk.Label(self.main_frame, text="Username:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.fp_username_entry = tk.Entry(self.main_frame, font=("Arial", 12), width=30, bd=2, relief="solid")
        self.fp_username_entry.pack(pady=5)
        
        tk.Label(self.main_frame, text="New Password:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.fp_password_entry = tk.Entry(self.main_frame, show='*', font=("Arial", 12), width=30, bd=2, relief="solid")
        self.fp_password_entry.pack(pady=5)
        
        tk.Label(self.main_frame, text="Confirm New Password:", font=("Arial", 12), bg='#f0f0f0').pack(pady=(10, 0))
        self.fp_confirm_password_entry = tk.Entry(self.main_frame, show='*', font=("Arial", 12), width=30, bd=2, relief="solid")
        self.fp_confirm_password_entry.pack(pady=5)

        tk.Button(self.main_frame, text="Reset Password", font=("Arial", 14, "bold"), bg='#e74c3c', fg='white', 
                  width=20, relief="raised", command=self.reset_password).pack(pady=20, ipady=5)

        tk.Button(self.main_frame, text="Back to Login", font=("Arial", 10), bg='#f0f0f0', fg='#3498db', bd=0, 
                  command=self.show_login).pack()

    # Core Authentication Functions
    def login_user(self):
        username = self.login_username_entry.get().strip()
        password = self.login_password_entry.get()

        if not username or not password:
            messagebox.showwarning("Input Error", "Username and password cannot be empty.")
            return

        cursor.execute("SELECT password_hash, password_salt FROM users WHERE username = ?", (username,))
        result = cursor.fetchone()

        if result:
            stored_hash, stored_salt = result
            if verify_password(stored_hash, stored_salt, password):
                messagebox.showinfo("Success", "Login successful!")
                self.root.destroy()
                StudentManagementApp(tk.Tk()) # Launch the main app
            else:
                messagebox.showerror("Login Failed", "Invalid username or password.")
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
    


    def register_user(self):
        username = self.reg_username_entry.get().strip()
        password = self.reg_password_entry.get()
        confirm_password = self.reg_confirm_password_entry.get()
        
        if not username or not password or not confirm_password:
            messagebox.showwarning("Input Error", "All fields are required.")
            return

        if password != confirm_password:
            messagebox.showerror("Registration Failed", "Passwords do not match.")
            return

        try:
            hashed_password, salt = hash_password(password)
            cursor.execute("INSERT INTO users (username, password_hash, password_salt) VALUES (?, ?, ?)",
                            (username, hashed_password, salt))
            conn.commit()
            messagebox.showinfo("Success", "Registration successful! You can now log in.")
            self.show_login()
        except sqlite3.IntegrityError:
            messagebox.showerror("Registration Failed", "Username already exists.")
        except Exception as e:
            messagebox.showerror("Registration Failed", f"An unexpected error occurred: {e}")

    def reset_password(self):
        username = self.fp_username_entry.get().strip()
        new_password = self.fp_password_entry.get()
        confirm_password = self.fp_confirm_password_entry.get()

        if not username or not new_password or not confirm_password:
            messagebox.showwarning("Input Error", "All fields are required.")
            return

        if new_password != confirm_password:
            messagebox.showerror("Reset Failed", "Passwords do not match.")
            return
            
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        result = cursor.fetchone()

        if result:
            try:
                hashed_password, salt = hash_password(new_password)
                cursor.execute("UPDATE users SET password_hash = ?, password_salt = ? WHERE username = ?",
                                    (hashed_password, salt, username))
                conn.commit()
                messagebox.showinfo("Success", "Password reset successfully!")
                self.show_login()
            except Exception as e:
                messagebox.showerror("Reset Failed", f"An unexpected error occurred: {e}")
        else:
            messagebox.showerror("Reset Failed", "Username not found.")
            
# =============================================================================
#  Main Student Management Application (Your Original Code)
# =============================================================================

class StudentManagementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🎓 Student Management & Attendance System")
        self.root.geometry("1400x800")
        self.root.configure(bg="#f0f2f5")
        
        logout_button = tk.Button(self.root, text="🚪 Logout",
                                  font=("Arial", 12, "bold"),
                                  bg="red", fg="white",
                                  command=self.logout_user)
        logout_button.pack(anchor="ne", padx=20, pady=10)
        
       
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TNotebook.Tab", font=("Arial", 12, "bold"), padding=[10, 5])
        style.configure("TButton", font=("Arial", 10, "bold"), padding=6)
        style.configure("Treeview.Heading", font=("Arial", 11, "bold"))
        style.configure("Treeview", font=("Arial", 10))

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

        self.uploaded_photo_bytes = None
        self.selected_student_id = None
        self.selected_professor_id = None
        self.selected_cc_id = None

        self.create_tabs()
        self.refresh_student_table()
        self.refresh_professor_table()
        self.refresh_cc_table()
        self.populate_dynamic_dropdowns()
        
    
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    
    def logout_user(self):
        """Handle logout action"""
        confirm = messagebox.askyesno("Logout", "Are you sure you want to logout?")
        if confirm:
            self.root.destroy()
            # After destroying, re-open login window
            login_root = tk.Tk()
            AuthApp(login_root)
            login_root.mainloop()

    def on_closing(self):
        if conn:
            conn.close()
        self.root.destroy()

    def import_students_from_excel(self):
        file_path = filedialog.askopenfilename(
            title="Select Excel File",
            filetypes=[("Excel Files", "*.xlsx *.xls")]
        )
        if not file_path:
            return

        try:
            df = pd.read_excel(file_path)

            # Ensure required columns exist
            required_columns = ["Name", "Roll", "Email", "Semester", "Division", "Phone", "Address"]
            for col in required_columns:
                if col not in df.columns:
                    messagebox.showerror("Invalid File", f"Missing required column: {col}")
                    return

            for _, row in df.iterrows():
                try:
                    cursor.execute("""
                        INSERT INTO students (name, roll, email, sem, division, phone, address)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        row["Name"], row["Roll"], row["Email"], 
                        row["Semester"], row["Division"], 
                        str(row.get("Phone", "")), str(row.get("Address", ""))
                    ))
                except sqlite3.IntegrityError:
                    # Skip duplicate roll numbers
                    pass

            conn.commit()
            messagebox.showinfo("Success", "Students imported successfully!")
            self.refresh_student_table()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to import: {e}")


        
        
    def create_tabs(self):
        # ---------- Tab 1: Student Registration ----------
        self.tab_register = tk.Frame(self.notebook, bg="#f0f2f5")
        self.notebook.add(self.tab_register, text="📝 Student Registration")

        tk.Label(self.tab_register, text="Student Registration Form", 
                  font=("Arial", 24, "bold"), bg="#f0f2f5", fg="#2c3e50").pack(pady=15)

        form_frame = tk.Frame(self.tab_register, bg="white", bd=2, relief="ridge")
        form_frame.pack(pady=10, padx=30, fill="x")

        form_grid = tk.Frame(form_frame, bg="white")
        form_grid.pack(padx=20, pady=20, fill="both", expand=True)

        # Left Column - Basic Info Section
        basic_info_frame = tk.Frame(form_grid, bg="white", bd=1, relief="solid")
        basic_info_frame.grid(row=0, column=0, padx=20, pady=10, sticky="n")

        tk.Label(basic_info_frame, text="Basic Information", font=("Arial", 16, "bold"), bg="white", fg="#34495e").grid(row=0, column=0, columnspan=2, pady=(0,15))
        labels = ["Full Name *:", "Roll Number *:", "Email *:", "Semester *:", "Division *:"]
        entries = [tk.Entry(basic_info_frame, font=("Arial", 12), width=25) for _ in range(4)]
        self.entry_division = ttk.Combobox(basic_info_frame, values=["A", "B", "C", "D", "E","F","G","H"], font=("Arial", 12), width=23, state="readonly")
        entries.append(self.entry_division)

        for i, (label_text, entry) in enumerate(zip(labels, entries)):
            tk.Label(basic_info_frame, text=label_text, font=("Arial", 12), bg="white").grid(row=i+1, column=0, sticky="w", pady=5, padx=5)
            entry.grid(row=i+1, column=1, pady=5, padx=5, sticky="ew")
        self.entry_name, self.entry_roll, self.entry_email, self.entry_sem = entries[0:4]

        # Right Column - Additional Info & Photo Section
        additional_info_frame = tk.Frame(form_grid, bg="white", bd=1, relief="solid")
        additional_info_frame.grid(row=0, column=1, padx=20, pady=10, sticky="n")

        tk.Label(additional_info_frame, text="Additional Information", font=("Arial", 16, "bold"), bg="white", fg="#34495e").grid(row=0, column=0, columnspan=2, pady=(0,15))
        tk.Label(additional_info_frame, text="Phone:", font=("Arial", 12), bg="white").grid(row=1, column=0, sticky="w", pady=5, padx=5)
        self.entry_phone = tk.Entry(additional_info_frame, font=("Arial", 12), width=25)
        self.entry_phone.grid(row=1, column=1, pady=5, padx=5, sticky="ew")

        tk.Label(additional_info_frame, text="Address:", font=("Arial", 12), bg="white").grid(row=2, column=0, sticky="nw", pady=5, padx=5)
        self.entry_address = tk.Text(additional_info_frame, font=("Arial", 12), width=25, height=4, bd=1, relief="solid")
        self.entry_address.grid(row=2, column=1, pady=5, padx=5, sticky="ew")

        tk.Label(additional_info_frame, text="Photo:", font=("Arial", 12), bg="white").grid(row=3, column=0, sticky="nw", pady=5, padx=5)
        photo_frame = tk.Frame(additional_info_frame, bg="white", bd=1, relief="solid")
        photo_frame.grid(row=3, column=1, pady=5, padx=5, sticky="ew")
        self.lbl_photo = tk.Label(photo_frame, bg="#ecf0f1", bd=2, relief="solid", width=12, height=6, text="No Photo", font=("Arial", 10))
        self.lbl_photo.pack(pady=5, padx=5)
        tk.Button(photo_frame, text="📷 Upload Photo", font=("Arial", 10, "bold"), bg="#3498db", fg="white", command=self.upload_photo).pack(pady=(0,5))

        # Button Frame
        btn_frame = tk.Frame(form_frame, bg="white")
        btn_frame.pack(pady=20, fill="x")
        self.btn_submit = tk.Button(btn_frame, text="✅ Register Student", font=("Arial", 14, "bold"), bg="#27ae60", fg="white", command=self.register_student, padx=20)
        self.btn_submit.pack(side="left", padx=10, expand=True)
        tk.Button(btn_frame, text="🗑 Clear Form", font=("Arial", 14, "bold"), bg="#e74c3c", fg="white", command=self.clear_register_form, padx=20).pack(side="left", padx=10, expand=True)
        tk.Button(btn_frame, text="📂 Import from Excel", 
          font=("Arial", 14, "bold"), 
          bg="#f39c12", fg="white", 
          command=self.import_students_from_excel, padx=20).pack(side="left", padx=10, expand=True)

        # ---------- Tab 2: Student List & Management ----------
        self.tab_list = tk.Frame(self.notebook, bg="#f0f2f5")
        self.notebook.add(self.tab_list, text="📋 Student Management")

        top_frame = tk.Frame(self.tab_list, bg="#f0f2f5")
        top_frame.pack(fill="x", padx=20, pady=10)

        tk.Label(top_frame, text="Student List & Management", font=("Arial", 20, "bold"), bg="#f0f2f5", fg="#2c3e50").pack(side="left")

        search_frame = tk.Frame(top_frame, bg="#f0f2f5")
        search_frame.pack(side="right")
        tk.Label(search_frame, text="Search:", font=("Arial", 12), bg="#f0f2f5").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, font=("Arial", 12), width=20)
        search_entry.pack(side="left", padx=5)
        search_entry.bind('<KeyRelease>', lambda e: self.search_students())
        ttk.Button(search_frame, text="🔍", command=self.search_students).pack(side="left")
        ttk.Button(search_frame, text="🔄", command=self.refresh_student_table).pack(side="left", padx=5)

        table_frame = tk.Frame(self.tab_list)
        table_frame.pack(fill="both", expand=True, padx=20, pady=10)

        columns = ("ID", "Name", "Roll", "Email", "Semester", "Division", "Phone")
        self.student_table = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)

        for col in columns:
            self.student_table.heading(col, text=col, anchor=tk.CENTER)
            if col == "ID":
                self.student_table.column(col, width=50, anchor=tk.CENTER)
            elif col in ["Name", "Email"]:
                self.student_table.column(col, width=200)
            else:
                self.student_table.column(col, width=120, anchor=tk.CENTER)

        v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.student_table.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.student_table.xview)
        self.student_table.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        self.student_table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        self.student_table.bind('<<TreeviewSelect>>', self.on_student_select)

        mgmt_frame = tk.Frame(self.tab_list, bg="#f0f2f5")
        mgmt_frame.pack(pady=10)

        ttk.Button(mgmt_frame, text="✏️ Edit Student", command=self.edit_student).grid(row=0, column=0, padx=5, ipady=5)
        ttk.Button(mgmt_frame, text="🗑 Delete Student", command=self.delete_student).grid(row=0, column=1, padx=5, ipady=5)
        ttk.Button(mgmt_frame, text="👁 View Attendance", command=self.view_attendance).grid(row=0, column=2, padx=5, ipady=5)
        ttk.Button(mgmt_frame, text="📊 Statistics", command=self.get_statistics).grid(row=0, column=3, padx=5, ipady=5)
        ttk.Button(mgmt_frame, text="📄 Generate PDF Report", command=self.generate_attendance_pdf).grid(row=0, column=4, padx=5, ipady=5)

        # ---------- Tab 3: Mark Attendance ----------
        self.tab_attendance = tk.Frame(self.notebook, bg="#f0f2f5")
        self.notebook.add(self.tab_attendance, text="✅ Mark Attendance")

        att_form_inner = tk.Frame(self.tab_attendance, bg="white", bd=2, relief="ridge")
        att_form_inner.pack(pady=20, padx=50, fill="x")

        tk.Label(att_form_inner, text="Mark Attendance", font=("Arial", 20, "bold"), bg="white", fg="#2c3e50").pack(pady=20)
        tk.Label(att_form_inner, text="Select student from the Student Management tab first or use the field below.", font=("Arial", 12, "italic"), bg="white", fg="#7f8c8d").pack(pady=10)

        form_grid_att = tk.Frame(att_form_inner, bg="white")
        form_grid_att.pack(pady=10, padx=10)

        def create_label_entry(parent, row, text, var=None, options=None, type="entry"):
            tk.Label(parent, text=text, font=("Arial", 12, "bold"), bg="white", anchor="w").grid(row=row, column=0, padx=10, pady=5, sticky="w")
            if type == "entry":
                entry = ttk.Entry(parent, textvariable=var, font=("Arial", 12), width=30)
                entry.grid(row=row, column=1, padx=10, pady=5, sticky="ew")
                return entry
            elif type == "dropdown":
                dropdown = ttk.Combobox(parent, textvariable=var, values=options, font=("Arial", 12), width=28, state="readonly")
                dropdown.grid(row=row, column=1, padx=10, pady=5, sticky="ew")
                return dropdown
            return None

        self.lecture_var = tk.StringVar()
        self.professor_var = tk.StringVar(value="Select Professor")
        self.duration_var = tk.StringVar(value="Select Time Duration")
        self.absent_roll_var = tk.StringVar()
        self.date_var = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.status_var = tk.StringVar(value="Present")
    

        create_label_entry(form_grid_att, 0, "Lecture Name:", var=self.lecture_var)
        self.professor_menu = create_label_entry(form_grid_att, 1, "Professor Name:", var=self.professor_var, options=[], type="dropdown")
        create_label_entry(form_grid_att, 2, "Lecture Duration:", var=self.duration_var, options=["8:00 - 8:55", "8:55 - 9:45", "10:00 - 10:50","10:00 - 10:50","12:30 - 01:20","01:20 - 02:10"], type="dropdown")

        tk.Label(form_grid_att, text="Mark ABSENT by Roll:", font=("Arial", 12, "bold"), bg="white", fg="#e74c3c", anchor="w").grid(row=3, column=0, padx=10, pady=(15,0), sticky="w")
        absent_roll_entry = ttk.Entry(form_grid_att, textvariable=self.absent_roll_var, font=("Arial", 12), width=30)
        absent_roll_entry.grid(row=3, column=1, padx=10, pady=(15,0), sticky="ew")
        tk.Label(form_grid_att, text="(Separate multiple rolls with commas, e.g., '1, 2, 3')", font=("Arial", 10, "italic"), bg="white", fg="#7f8c8d").grid(row=4, column=1, sticky="w", padx=10)

        tk.Label(form_grid_att, text="Status:", font=("Arial", 12, "bold"), bg="white", anchor="w").grid(row=5, column=0, padx=10, pady=(15,5), sticky="w")
        status_frame = tk.Frame(form_grid_att, bg="white")
        status_frame.grid(row=5, column=1, padx=10, pady=(15,5), sticky="w")
        ttk.Radiobutton(status_frame, text="Present", variable=self.status_var, value="Present").pack(side="left", padx=10)
        ttk.Radiobutton(status_frame, text="Absent", variable=self.status_var, value="Absent").pack(side="left", padx=10)

        tk.Label(form_grid_att, text="Date:", font=("Arial", 12, "bold"), bg="white", anchor="w").grid(row=6, column=0, padx=10, pady=5, sticky="w")
        date_entry = ttk.Entry(form_grid_att, textvariable=self.date_var, font=("Arial", 12), state='readonly', width=30)
        date_entry.grid(row=6, column=1, padx=10, pady=5, sticky="ew")

        ttk.Button(att_form_inner, text="✔ Mark Attendance", command=self.mark_attendance).pack(pady=20, ipadx=10, ipady=5)

        # ---------- Tab 4: View Attendance ----------
        self.tab_view_attendance = tk.Frame(self.notebook, bg="#f0f2f5")
        self.notebook.add(self.tab_view_attendance, text="📅 View Attendance")

        main_view_frame = tk.Frame(self.tab_view_attendance, bg="#f0f2f5")
        main_view_frame.pack(fill="both", expand=True, padx=20, pady=20)

        left_view_frame = tk.Frame(main_view_frame, bg="white", bd=2, relief="ridge")
        left_view_frame.pack(side="left", fill="y", padx=(0, 20))

        tk.Label(left_view_frame, text="Select Date", font=("Arial", 16, "bold"), bg="white", fg="#34495e").pack(pady=10)
        self.cal = Calendar(left_view_frame, selectmode='day', date_pattern='y-mm-dd',
                       background='#f0f2f5', foreground='black', bordercolor='gray',
                       headersbackground='#3498db', headersforeground='white',
                       selectbackground='#2980b9', selectforeground='white')
        self.cal.pack(padx=10, pady=10)
        self.cal.bind("<<CalendarSelected>>", self.show_daily_attendance)

        # PAGINATION WIDGETS
        tk.Label(left_view_frame, text="View by Duration:", font=("Arial", 12, "bold"), bg="white").pack(pady=(10,5))
        self.duration_pagination_var = tk.StringVar()
        self.duration_pagination_menu = ttk.Combobox(left_view_frame, textvariable=self.duration_pagination_var, state="readonly", width=25)
        self.duration_pagination_menu.pack(padx=10, pady=5)
        self.duration_pagination_menu.bind("<<ComboboxSelected>>", self.show_paginated_attendance)

        # NEW PDF GENERATION & EMAIL BUTTONS
        report_frame = tk.Frame(left_view_frame, bg="white", bd=1, relief="solid")
        report_frame.pack(padx=10, pady=20, fill="x")
        tk.Label(report_frame, text="Daily Reports", font=("Arial", 14, "bold"), bg="white", fg="#34495e").pack(pady=(5,10))
        ttk.Button(report_frame, text="Generate & Download Daily Report", command=self.generate_and_download_consolidated).pack(pady=5, ipadx=5, padx=10)

        tk.Label(report_frame, text="Send via Email:", font=("Arial", 12, "bold"), bg="white").pack(pady=(10, 5))
        tk.Label(report_frame, text="Select Professor:", font=("Arial", 10), bg="white").pack(pady=(5,2), padx=5)
        self.professor_email_var = tk.StringVar(value="Select Professor")
        self.professor_email_menu = ttk.Combobox(report_frame, textvariable=self.professor_email_var, values=[], state="readonly", width=25)
        self.professor_email_menu.pack(pady=5, padx=5)

        tk.Label(report_frame, text="Select Class Coordinator:", font=("Arial", 10), bg="white").pack(pady=(5,2), padx=5)
        self.cc_email_var = tk.StringVar(value="Select Class Coordinator")
        self.cc_email_menu = ttk.Combobox(report_frame, textvariable=self.cc_email_var, values=[], state="readonly", width=25)
        self.cc_email_menu.pack(pady=5, padx=5)


        ttk.Button(report_frame, text="Send Daily Report", command=self.send_consolidated_pdf_email).pack(pady=(5,10), ipadx=5, padx=10)


        right_view_frame = tk.Frame(main_view_frame, bg="white", bd=2, relief="ridge")
        right_view_frame.pack(side="right", fill="both", expand=True)

        tk.Label(right_view_frame, text="Daily Attendance Records", font=("Arial", 16, "bold"), bg="white", fg="#2c3e50").pack(pady=10)

        daily_att_table_frame = tk.Frame(right_view_frame)
        daily_att_table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        daily_att_columns = ("Name", "Roll", "Lecture", "Professor", "Duration", "Status")
        self.daily_attendance_table = ttk.Treeview(daily_att_table_frame, columns=daily_att_columns, show="headings")

        for col in daily_att_columns:
            self.daily_attendance_table.heading(col, text=col, anchor=tk.CENTER)
            self.daily_attendance_table.column(col, anchor=tk.CENTER, width=100)

        v_scrollbar_daily = ttk.Scrollbar(daily_att_table_frame, orient="vertical", command=self.daily_attendance_table.yview)
        h_scrollbar_daily = ttk.Scrollbar(daily_att_table_frame, orient="horizontal", command=self.daily_attendance_table.xview)
        self.daily_attendance_table.configure(yscrollcommand=v_scrollbar_daily.set, xscrollcommand=h_scrollbar_daily.set)
        self.daily_attendance_table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar_daily.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar_daily.pack(side=tk.BOTTOM, fill=tk.X)


        # ---------- Tab 5: Staff & CR Management ----------
        self.tab_staff_mgmt = tk.Frame(self.notebook, bg="#f0f2f5")
        self.notebook.add(self.tab_staff_mgmt, text="👨‍🏫 Staff & CR Management")

        staff_main_frame = tk.Frame(self.tab_staff_mgmt, bg="#f0f2f5")
        staff_main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Professor Management
        prof_frame = tk.Frame(staff_main_frame, bg="white", bd=2, relief="ridge")
        prof_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(prof_frame, text="Professor Management", font=("Arial", 16, "bold"), bg="white", fg="#34495e").pack(pady=10)
        prof_form_frame = tk.Frame(prof_frame, bg="white")
        prof_form_frame.pack(pady=10)

        tk.Label(prof_form_frame, text="Name:", font=("Arial", 12), bg="white").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.professor_name_entry = ttk.Entry(prof_form_frame, font=("Arial", 12), width=25)
        self.professor_name_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        tk.Label(prof_form_frame, text="Email:", font=("Arial", 12), bg="white").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.professor_email_entry = ttk.Entry(prof_form_frame, font=("Arial", 12), width=25)
        self.professor_email_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        ttk.Button(prof_form_frame, text="Add Professor", command=self.add_professor).grid(row=2, column=0, columnspan=2, pady=10, ipady=5)

        prof_table_frame = tk.Frame(prof_frame)
        prof_table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        prof_columns = ("ID", "Name", "Email")
        self.professor_table = ttk.Treeview(prof_table_frame, columns=prof_columns, show="headings", height=10)

        for col in prof_columns:
            self.professor_table.heading(col, text=col)
            if col == "ID":
                self.professor_table.column(col, width=50, anchor=tk.CENTER)
            else:
                self.professor_table.column(col, width=150)
                
        self.professor_table.bind('<<TreeviewSelect>>', self.on_professor_select)
        self.professor_table.pack(side="left", fill="both", expand=True)
        ttk.Scrollbar(prof_table_frame, orient="vertical", command=self.professor_table.yview).pack(side="right", fill="y")

        prof_mgmt_buttons = tk.Frame(prof_frame, bg="white")
        prof_mgmt_buttons.pack(pady=10)
        ttk.Button(prof_mgmt_buttons, text="Edit", command=self.edit_professor).pack(side="left", padx=5, ipady=5)
        ttk.Button(prof_mgmt_buttons, text="Delete", command=self.delete_professor).pack(side="left", padx=5, ipady=5)


        # Class Coordinator Management
        cc_frame = tk.Frame(staff_main_frame, bg="white", bd=2, relief="ridge")
        cc_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))

        tk.Label(cc_frame, text="Class Coordinator Management", font=("Arial", 16, "bold"), bg="white", fg="#34495e").pack(pady=10)
        cc_form_frame = tk.Frame(cc_frame, bg="white")
        cc_form_frame.pack(pady=10)

        tk.Label(cc_form_frame, text="Name:", font=("Arial", 12), bg="white").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.cc_name_entry = ttk.Entry(cc_form_frame, font=("Arial", 12), width=25)
        self.cc_name_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        tk.Label(cc_form_frame, text="Email:", font=("Arial", 12), bg="white").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.cc_email_entry = ttk.Entry(cc_form_frame, font=("Arial", 12), width=25)
        self.cc_email_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        ttk.Button(cc_form_frame, text="Add Class Coordinator", command=self.add_cc).grid(row=2, column=0, columnspan=2, pady=10, ipady=5)

        cc_table_frame = tk.Frame(cc_frame)
        cc_table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        cc_columns = ("ID", "Name", "Email")
        self.cc_table = ttk.Treeview(cc_table_frame, columns=cc_columns, show="headings", height=10)

        for col in cc_columns:
            self.cc_table.heading(col, text=col)
            if col == "ID":
                self.cc_table.column(col, width=50, anchor=tk.CENTER)
            else:
                self.cc_table.column(col, width=150)

        self.cc_table.bind('<<TreeviewSelect>>', self.on_cc_select)
        self.cc_table.pack(side="left", fill="both", expand=True)
        ttk.Scrollbar(cc_table_frame, orient="vertical", command=self.cc_table.yview).pack(side="right", fill="y")

        cc_mgmt_buttons = tk.Frame(cc_frame, bg="white")
        cc_mgmt_buttons.pack(pady=10)
        ttk.Button(cc_mgmt_buttons, text="Edit", command=self.edit_cc).pack(side="left", padx=5, ipady=5)
        ttk.Button(cc_mgmt_buttons, text="Delete", command=self.delete_cc).pack(side="left", padx=5, ipady=5)

    def on_tab_change(self, event):
        """Refreshes tables and dropdowns when the tab is changed."""
        tab_name = self.notebook.tab(self.notebook.select(), "text")
        if tab_name == "📋 Student Management":
            self.refresh_student_table()
        elif tab_name == "📅 View Attendance":
            self.show_daily_attendance()
        elif tab_name == "👨‍🏫 Staff & CR Management":
            self.refresh_professor_table()
            self.refresh_cc_table()
            
        self.populate_dynamic_dropdowns()

    # ------------ Student Management Functions ------------

    def register_student(self):
        """Register new student in database"""
        name = self.entry_name.get().strip()
        roll = self.entry_roll.get().strip()
        email = self.entry_email.get().strip()
        sem = self.entry_sem.get().strip()
        division = self.entry_division.get().strip()
        phone = self.entry_phone.get().strip()
        address = self.entry_address.get("1.0", tk.END).strip()

        if not all([name, roll, email, sem, division]):
            messagebox.showerror("Error", "Name, Roll, Email, Semester, and Division are required!")
            return

        try:
            cursor.execute("""INSERT INTO students 
                              (name, roll, email, sem, division, phone, address, photo) 
                              VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                           (name, roll, email, sem, division, phone, address, self.uploaded_photo_bytes))
            conn.commit()
            messagebox.showinfo("Success", "Student registered successfully!")
            self.clear_register_form()
            self.refresh_student_table()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Roll number already exists!")
        except Exception as e:
            messagebox.showerror("Error", f"Database error: {str(e)}")

    def update_student(self):
        """Update selected student information"""
        selection = self.student_table.selection()
        if not selection:
            messagebox.showerror("Error", "Please select a student to edit!")
            return
        
        item = self.student_table.item(selection[0])
        self.selected_student_id = item['values'][0]
        
        name = self.entry_name.get().strip()
        roll = self.entry_roll.get().strip()
        email = self.entry_email.get().strip()
        sem = self.entry_sem.get().strip()
        division = self.entry_division.get().strip()
        phone = self.entry_phone.get().strip()
        address = self.entry_address.get("1.0", tk.END).strip()

        if not all([name, roll, email, sem, division]):
            messagebox.showerror("Error", "Name, Roll, Email, Semester, and Division are required!")
            return

        try:
            cursor.execute("""UPDATE students SET 
                              name=?, roll=?, email=?, sem=?, division=?, phone=?, address=?, photo=?
                              WHERE id=?""",
                           (name, roll, email, sem, division, phone, address, self.uploaded_photo_bytes, self.selected_student_id))
            conn.commit()
            messagebox.showinfo("Success", "Student updated successfully!")
            self.clear_register_form()
            self.refresh_student_table()
            self.selected_student_id = None
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Roll number already exists!")
        except Exception as e:
            messagebox.showerror("Error", f"Database error: {str(e)}")

    def upload_photo(self):
        """Upload student photo"""
        file_path = filedialog.askopenfilename(
            title="Select Photo",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif *.bmp")]
        )
        if file_path:
            try:
                img = Image.open(file_path)
                img = img.resize((100, 100), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self.lbl_photo.config(image=photo, text="")
                self.lbl_photo.image = photo

                with open(file_path, "rb") as file:
                    self.uploaded_photo_bytes = file.read()
            except Exception as e:
                messagebox.showerror("Error", f"Could not load image: {str(e)}")

    def clear_register_form(self):
        """Clear all registration form fields"""
        self.entry_name.delete(0, tk.END)
        self.entry_roll.delete(0, tk.END)
        self.entry_email.delete(0, tk.END)
        self.entry_sem.delete(0, tk.END)
        self.entry_division.set("")
        self.entry_phone.delete(0, tk.END)
        self.entry_address.delete("1.0", tk.END)
        self.lbl_photo.config(image='', text="No Photo")
        self.lbl_photo.image = None
        self.uploaded_photo_bytes = None
        self.selected_student_id = None
        self.btn_submit.config(text="✅ Register Student", command=self.register_student)

    def refresh_student_table(self):
        """Fetch students from DB and display in table"""
        for row in self.student_table.get_children():
            self.student_table.delete(row)
        
        try:
            cursor.execute("SELECT id, name, roll, email, sem, division, phone FROM students ORDER BY name")
            for row in cursor.fetchall():
                self.student_table.insert("", "end", values=row)
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch students: {str(e)}")

    def on_student_select(self, event):
        """Handle student selection from table"""
        selection = self.student_table.selection()
        if selection:
            item = self.student_table.item(selection[0])
            self.selected_student_id = item['values'][0]

    def edit_student(self):
        """Load selected student data for editing"""
        selection = self.student_table.selection()
        if not selection:
            messagebox.showerror("Error", "Please select a student to edit!")
            return
        
        item = self.student_table.item(selection[0])
        self.selected_student_id = item['values'][0]
        
        try:
            cursor.execute("SELECT * FROM students WHERE id=?", (self.selected_student_id,))
            student = cursor.fetchone()
            
            if student:
                self.clear_register_form()
                self.entry_name.insert(0, student[1])
                self.entry_roll.insert(0, student[2])
                self.entry_email.insert(0, student[3])
                self.entry_sem.insert(0, student[4])
                self.entry_division.set(student[5])
                if student[6]: self.entry_phone.insert(0, student[6])
                if student[7]: self.entry_address.insert("1.0", student[7])
                
                if student[8]:
                    self.uploaded_photo_bytes = student[8]
                    try:
                        img = Image.open(io.BytesIO(self.uploaded_photo_bytes))
                        img = img.resize((100, 100), Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(img)
                        self.lbl_photo.config(image=photo, text="")
                        self.lbl_photo.image = photo
                    except:
                        pass
                
                self.btn_submit.config(text="✏️ Update Student", command=self.update_student)
                self.notebook.select(0)
                
        except Exception as e:
            messagebox.showerror("Error", f"Could not load student data: {str(e)}")

    def delete_student(self):
        """Delete student from database"""
        selection = self.student_table.selection()
        if not selection:
            messagebox.showerror("Error", "Please select a student to delete!")
            return
        
        item = self.student_table.item(selection[0])
        student_id, student_name = item['values'][0], item['values'][1]
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {student_name}?\nThis will also delete all attendance records."):
            try:
                cursor.execute("DELETE FROM attendance WHERE student_id=?", (student_id,))
                cursor.execute("DELETE FROM students WHERE id=?", (student_id,))
                conn.commit()
                self.refresh_student_table()
                messagebox.showinfo("Success", "Student deleted successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete student: {str(e)}")

    def search_students(self):
        """Search students by name or roll number"""
        search_term = self.search_var.get().strip()
        
        for row in self.student_table.get_children():
            self.student_table.delete(row)
        
        if search_term:
            try:
                cursor.execute("""SELECT id, name, roll, email, sem, division, phone FROM students 
                                  WHERE name LIKE ? OR roll LIKE ? 
                                  ORDER BY name""", 
                               (f'%{search_term}%', f'%{search_term}%'))
                for row in cursor.fetchall():
                    self.student_table.insert("", "end", values=row)
            except Exception as e:
                messagebox.showerror("Error", f"Search error: {str(e)}")
        else:
            self.refresh_student_table()

    def send_consolidated_pdf_email(self):
        """
        Generates and sends the consolidated PDF to selected recipients and a static admin email.
        """
        # Define the static recipient's details here for easy modification
        STATIC_RECIPIENT_EMAIL = "snehal.sathwara@rku.ac.in"
        STATIC_RECIPIENT_NAME = "Snehal Sathwara (Admin)"

        selected_date = self.cal.get_date()
        selected_professor = self.professor_email_var.get()
        selected_cc = self.cc_email_var.get()

        # These lists will hold the dynamically selected recipients
        dynamic_recipients = []
        dynamic_recipient_names = []

        # Get email for the selected Professor
        if selected_professor and selected_professor != "Select Professor":
            professors_map = self.get_professors()
            professor_email = professors_map.get(selected_professor)
            if professor_email:
                dynamic_recipients.append(professor_email)
                dynamic_recipient_names.append(selected_professor)

        # Get email for the selected Class Coordinator
        if selected_cc and selected_cc != "Select Class Coordinator":
            cc_map = self.get_class_coordinators()
            cc_email = cc_map.get(selected_cc)
            if cc_email:
                dynamic_recipients.append(cc_email)
                dynamic_recipient_names.append(selected_cc)

        # --- Validation ---
        if not selected_date:
            messagebox.showerror("Error", "Please select a date from the calendar.")
            return

        # This validation ensures a primary recipient (Professor/CC) is still chosen
        if not dynamic_recipients:
            messagebox.showerror("Error", "Please select at least one primary recipient (Professor or Class Coordinator).")
            return

        # --- PDF Generation ---
        pdf_path = self.create_consolidated_pdf(selected_date)

        if pdf_path:
            # --- Build Final Recipient List for Confirmation and Sending ---

            # Add the static recipient's name for display in the confirmation box
            all_recipient_names = dynamic_recipient_names + [STATIC_RECIPIENT_NAME]

            confirmation_message = (f"Are you sure you want to email the daily attendance report "
                                  f"for {selected_date} to the following recipients?\n\n"
                                  f"- {'\n- '.join(all_recipient_names)}")

            if messagebox.askyesno("Confirm Send", confirmation_message):
                # Combine dynamic recipients with the static email address.
                # Using a set handles any potential duplicates automatically.
                final_email_list = set(dynamic_recipients)
                final_email_list.add(STATIC_RECIPIENT_EMAIL)

                # Send the email to the final, complete list of recipients
                self.send_email_with_pdf(pdf_path, list(final_email_list))

    def mark_attendance(self):
        """
        Marks attendance based on the selected status.
        - If 'Absent', marks specified students as Absent and all others as Present.
        - If 'Present', marks selected student as Present and all others as Absent.
        """
        lecture = self.lecture_var.get().strip()
        professor = self.professor_var.get().strip()
        duration = self.duration_var.get().strip()
        absent_rolls_input = self.absent_roll_var.get().strip()
        status = self.status_var.get().strip()
        current_date = self.date_var.get()

        # --- Initial validation ---
        if not all([lecture, professor, duration]) or professor == "Select Professor" or duration == "Select Time Duration":
            messagebox.showerror("Error", "Please fill all attendance fields (Lecture, Professor, Duration)!")
            return

        # =============================================================================
        # Case 1: Status is 'Absent'
        # =============================================================================
        if status == 'Absent':
            absent_students_to_mark = []  # List to hold (student_id, student_name) tuples

            # Indent this block to be INSIDE 'if status == "Absent":'
            # Priority 1: Check for roll numbers in the input box
            if absent_rolls_input:
                absent_rolls = [roll.strip() for roll in absent_rolls_input.split(',') if roll.strip()]
                if not absent_rolls:
                    messagebox.showerror("Error", "Invalid absent roll numbers. Please enter one or more roll numbers separated by commas.")
                    return

                for roll in absent_rolls:
                    cursor.execute("SELECT id, name FROM students WHERE roll=?", (roll,))
                    result = cursor.fetchone()
                    if result:
                        absent_students_to_mark.append(result)
                    else:
                        messagebox.showwarning("Warning", f"No student found with roll number: {roll}. Skipping.")

            # Priority 2: If no rolls entered, check for a selection in the table
            elif self.student_table.selection():
                selection = self.student_table.selection()[0]
                item = self.student_table.item(selection)
                student_id = item['values'][0]
                student_name = item['values'][1]
                absent_students_to_mark.append((student_id, student_name))

            # If no student is specified by either method
            else:
                messagebox.showerror("Error", "To use the 'Absent' status, please either select a student or enter roll number(s).")
                return

            if not absent_students_to_mark:
                messagebox.showerror("Error", "No valid students were identified to be marked absent.")
                return

            try:
                # Get the IDs of the students to be marked absent for quick checking
                absent_student_ids = {student[0] for student in absent_students_to_mark}

                # Get a list of ALL students from the database
                cursor.execute("SELECT id FROM students")
                all_students = cursor.fetchall()

                if not all_students:
                    messagebox.showerror("Error", "No students found in the database.")
                    return

                present_count = 0
                absent_count = 0

                # Loop through all students to mark their status
                for (student_id,) in all_students:
                    # Check if the current student is in our set of absent IDs
                    if student_id in absent_student_ids:
                        current_status = 'Absent'
                        absent_count += 1
                    else:
                        current_status = 'Present'
                        present_count += 1

                    # Insert the attendance record
                    cursor.execute("INSERT INTO attendance (student_id, lecture, professor, duration, status, date) VALUES (?, ?, ?, ?, ?, ?)",
                                   (student_id, lecture, professor, duration, current_status, current_date))

                conn.commit()
                messagebox.showinfo("Success", f"Attendance marked successfully.\n\n"
                                               f"Absent: {absent_count} student(s)\n"
                                               f"Present: {present_count} student(s)")
                self.clear_attendance_form()

            except Exception as e:
                conn.rollback()  # Rollback all changes if an error occurs
                messagebox.showerror("Database Error", f"Could not mark attendance: {str(e)}")

    # Case 2: Status is 'Present'
    # Behavior: Mark students from roll number input as Present, and all others as Absent.
    # =============================================================================
        elif status == 'Present':
            # Get the roll numbers from the same input box used for absentees
            present_rolls_input = self.absent_roll_var.get().strip()

        # Validate that the user has entered roll numbers
        if not present_rolls_input:
            messagebox.showerror("Error", "Please enter the roll number(s) of the PRESENT students in the 'Absent/Present Roll No(s)' text box.")
            return

        present_students_to_mark = []
        present_rolls = [roll.strip() for roll in present_rolls_input.split(',') if roll.strip()]
        
        if not present_rolls:
            messagebox.showerror("Error", "Invalid roll numbers. Please enter one or more roll numbers separated by commas.")
            return

        # Find the students corresponding to the entered roll numbers
        for roll in present_rolls:
            cursor.execute("SELECT id, name FROM students WHERE roll=?", (roll,))
            result = cursor.fetchone()
            if result:
                present_students_to_mark.append(result)
            else:
                messagebox.showwarning("Warning", f"No student found with roll number: {roll}. Skipping.")
        
        # Ensure at least one valid student was found
        if not present_students_to_mark:
            messagebox.showerror("Error", "No valid students were identified from the entered roll numbers.")
            return

        try:
            # Get the IDs of the students to be marked present for quick checking
            present_student_ids = {student[0] for student in present_students_to_mark}

            # Get a list of ALL students from the database
            cursor.execute("SELECT id FROM students")
            all_students = cursor.fetchall()

            if not all_students:
                messagebox.showerror("Error", "No students found in the database.")
                return

            present_count = 0
            absent_count = 0

            # Loop through all students to mark their status
            for (student_id,) in all_students:
                # Check if the current student is in our set of present IDs
                if student_id in present_student_ids:
                    current_status = 'Present'
                    present_count += 1
                else:
                    current_status = 'Absent'
                    absent_count += 1
                
                # Insert the attendance record for the student
                cursor.execute("INSERT INTO attendance (student_id, lecture, professor, duration, status, date) VALUES (?, ?, ?, ?, ?, ?)",
                               (student_id, lecture, professor, duration, current_status, current_date))
            
            conn.commit()
            messagebox.showinfo("Success", f"Attendance marked successfully.\n\n"
                                           f"Present: {present_count} student(s)\n"
                                           f"Absent: {absent_count} student(s)")
            self.clear_attendance_form()

        except Exception as e:
            conn.rollback() # Rollback all changes if an error occurs
            messagebox.showerror("Database Error", f"Could not mark attendance: {str(e)}")

    def clear_attendance_form(self):
        """Clear all attendance form fields"""
        self.lecture_var.set("")
        self.professor_var.set("Select Professor")
        self.duration_var.set("Select Time Duration")
        self.absent_roll_var.set("")

    def view_attendance(self):
        """View attendance of selected student"""
        selection = self.student_table.selection()
        if not selection:
            messagebox.showerror("Error", "Please select a student to view attendance!")
            return
        
        item = self.student_table.item(selection[0])
        student_id, student_name = item['values'][0], item['values'][1]
        
        try:
            cursor.execute("""SELECT lecture, professor, duration, status, date FROM attendance 
                              WHERE student_id=? ORDER BY date DESC""", (student_id,))
            records = cursor.fetchall()
            
            if not records:
                messagebox.showinfo("Attendance", f"No attendance records found for {student_name}")
            else:
                att_window = tk.Toplevel(self.root)
                att_window.title(f"Attendance - {student_name}")
                att_window.geometry("700x400")
                
                att_columns = ("Lecture", "Professor", "Duration", "Status", "Date")
                att_tree = ttk.Treeview(att_window, columns=att_columns, show="headings", height=15)
                
                for col in att_columns:
                    att_tree.heading(col, text=col)
                    att_tree.column(col, anchor=tk.CENTER)
                
                for record in records:
                    att_tree.insert("", "end", values=record)
                
                att_tree.pack(fill="both", expand=True, padx=10, pady=10)
                
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch attendance: {str(e)}")

    def get_statistics(self):
        """Show student statistics"""
        try:
            cursor.execute("SELECT COUNT(*) FROM students")
            total_students = cursor.fetchone()[0]
            
            cursor.execute("SELECT sem, COUNT(*) FROM students GROUP BY sem")
            sem_stats = cursor.fetchall()
            
            cursor.execute("SELECT COUNT(*) FROM attendance")
            total_attendance = cursor.fetchone()[0]
            
            stats_text = f"Total Students: {total_students}\n"
            stats_text += f"Total Attendance Records: {total_attendance}\n\n"
            stats_text += "Students by Semester:\n"
            for sem, count in sem_stats:
                stats_text += f"Semester {sem}: {count} students\n"
            
            messagebox.showinfo("Statistics", stats_text)
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch statistics: {str(e)}")

    def generate_attendance_pdf(self):
        """
        Generates a PDF report with separate tables for a student's present and absent records.
        """
        selection = self.student_table.selection()
        if not selection:
            messagebox.showerror("Error", "Please select a student to generate a PDF report!")
            return

        item = self.student_table.item(selection[0])
        student_id, student_name, student_roll = item['values'][0], item['values'][1], item['values'][2]

        try:
            cursor.execute("""SELECT lecture, professor, duration, status, date FROM attendance 
                              WHERE student_id=? ORDER BY date DESC""", (student_id,))
            records = cursor.fetchall()

            if not records:
                messagebox.showinfo("No Records", f"No attendance records found for {student_name}. PDF not generated.")
                return

            present_records = [rec for rec in records if rec[3].lower() == 'present']
            absent_records = [rec for rec in records if rec[3].lower() != 'present']

            pdf = FPDF()
            pdf.add_page()

            pdf.set_font("Arial", 'B', 18)
            pdf.cell(0, 10, "Student Attendance Report", ln=True, align='C')
            pdf.ln(5)

            pdf.set_font("Arial", '', 12)
            pdf.cell(0, 8, f"Name: {student_name}", ln=True)
            pdf.cell(0, 8, f"Roll Number: {student_roll}", ln=True)
            pdf.ln(5)
            
            pdf.set_font("Arial", 'B', 12)
            pdf.cell(0, 8, "Attendance Summary", ln=True)
            pdf.set_font("Arial", '', 12)
            pdf.cell(0, 8, f"Total Days Present: {len(present_records)}", ln=True)
            pdf.cell(0, 8, f"Total Days Absent: {len(absent_records)}", ln=True)
            pdf.ln(10)

            def draw_table(title, headers, data, col_widths):
                if not data: return
                pdf.set_font("Arial", 'B', 14)
                pdf.cell(0, 10, title, ln=True, align='L')
                pdf.ln(2)
                
                pdf.set_font("Arial", 'B', 10)
                pdf.set_fill_color(220, 220, 220)
                
                for i, header in enumerate(headers):
                    pdf.cell(col_widths[i], 10, header, border=1, fill=True, align='C')
                pdf.ln()
                
                pdf.set_font("Arial", '', 10)
                for row in data:
                    # Slicing row to exclude the 'status' column from the table itself
                    display_row = (row[0], row[1], row[2], row[4])
                    for i, item in enumerate(display_row):
                        pdf.cell(col_widths[i], 10, str(item), border=1, align='C')
                    pdf.ln()
                pdf.ln(10)

            table_headers = ["Lecture", "Professor", "Duration", "Date"]
            column_widths = [60, 45, 40, 45]

            draw_table("Present Records", table_headers, present_records, column_widths)
            draw_table("Absent Records", table_headers, absent_records, column_widths)

            file_path = f"Attendance_Report_{student_roll}.pdf"
            pdf.output(file_path)
            
            messagebox.showinfo("Success", f"PDF report for {student_name} generated and saved as:\n{os.path.abspath(file_path)}")

        except Exception as e:
            messagebox.showerror("Error", f"Could not generate PDF: {str(e)}")

    def get_professors(self):
        """Fetches all professor names and emails from the database."""
        try:
            cursor.execute("SELECT name, email FROM professors ORDER BY name")
            return {row[0]: row[1] for row in cursor.fetchall()}
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch professors: {str(e)}")
            return {}

    def get_class_coordinators(self):
        """Fetches all class coordinator names and emails from the database."""
        try:
            cursor.execute("SELECT name, email FROM class_coordinators ORDER BY name")
            return {row[0]: row[1] for row in cursor.fetchall()}
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch class coordinators: {str(e)}")
            return {}

    def populate_dynamic_dropdowns(self):
        """Refreshes all dropdown menus with dynamic data."""
        professors = list(self.get_professors().keys())
        class_coordinators = list(self.get_class_coordinators().keys())

        # Update Mark Attendance Tab dropdown
        self.professor_menu['values'] = professors
        
        # Update View Attendance Tab dropdowns
        self.professor_email_menu['values'] = professors
        self.cc_email_menu['values'] = class_coordinators

    def show_daily_attendance(self, event=None):
        """
        (PAGINATION LOGIC)
        Populates the duration dropdown and then the attendance table based on the selected date.
        """
        selected_date = self.cal.get_date()
        
        # Get all unique durations for the selected date
        try:
            cursor.execute("SELECT DISTINCT duration FROM attendance WHERE date = ?", (selected_date,))
            durations = [item[0] for item in cursor.fetchall()]
            self.duration_pagination_var.set("") # Clear previous selection
            self.duration_pagination_menu['values'] = durations
            
            # If there are durations, set the first one as default and show records
            if durations:
                self.duration_pagination_var.set(durations[0])
                self.show_paginated_attendance()
            else:
                # If no durations, clear the table
                for row in self.daily_attendance_table.get_children():
                    self.daily_attendance_table.delete(row)
                self.daily_attendance_table.insert("", "end", values=("No records found for this date.", "", "", "", "", ""))
                
        except Exception as e:
            messagebox.showerror("Database Error", f"Could not fetch attendance records: {str(e)}")

    def show_paginated_attendance(self, event=None):
        """
        (PAGINATION LOGIC)
        Shows attendance records for the selected date and time duration.
        This function is called when a duration is selected from the dropdown.
        """
        selected_date = self.cal.get_date()
        selected_duration = self.duration_pagination_var.get()
        
        for row in self.daily_attendance_table.get_children():
            self.daily_attendance_table.delete(row)
            
        if not selected_duration:
            return
            
        try:
            cursor.execute("""
                SELECT s.name, s.roll, a.lecture, a.professor, a.duration, a.status 
                FROM attendance a
                JOIN students s ON a.student_id = s.id
                WHERE a.date = ? AND a.duration = ?
                ORDER BY s.roll
            """, (selected_date, selected_duration))
            
            records = cursor.fetchall()
            
            if not records:
                self.daily_attendance_table.insert("", "end", values=("No records found for this duration.", "", "", "", "", ""))
            else:
                for record in records:
                    self.daily_attendance_table.insert("", "end", values=record)
                    
        except Exception as e:
            messagebox.showerror("Database Error", f"Could not fetch records: {str(e)}")

    def create_consolidated_pdf(self, date_str):
        """
        Generates a consolidated PDF report for a given date with separate tables for 
        present and absent students for each lecture session.
        """
        try:
            if not os.path.exists(pdf_output_folder):
                os.makedirs(pdf_output_folder)
            file_name = f"Daily_Attendance_Report_Consolidated_{date_str}.pdf"
            file_path = os.path.join(pdf_output_folder, file_name)
            cursor.execute("SELECT DISTINCT duration, lecture, professor FROM attendance WHERE date = ? ORDER BY duration", (date_str,))
            lecture_sessions = cursor.fetchall()
            if not lecture_sessions:
                messagebox.showinfo("No Records", f"No attendance records found for {date_str}.")
                return None
            pdf = FPDF()
            for duration, lecture, professor in lecture_sessions:
                pdf.add_page()
                pdf.set_font("Arial", 'B', 16)
                pdf.cell(0, 10, "Daily Attendance Report", ln=True, align='C')
                pdf.set_font("Arial", 'B', 14)
                pdf.cell(0, 8, f"Date: {date_str}", ln=True, align='C')
                pdf.ln(5)
                pdf.set_font("Arial", 'B', 12)
                pdf.cell(0, 8, f"Lecture: {lecture} | Professor: {professor} | Time: {duration}", ln=True)
                cursor.execute("SELECT s.name, s.roll, a.status FROM attendance a JOIN students s ON a.student_id = s.id WHERE a.date = ? AND a.duration = ? ORDER BY s.roll", (date_str, duration))
                all_students = cursor.fetchall()
                present_students = [(n, r) for n, r, s in all_students if s == 'Present']
                absent_students = [(n, r) for n, r, s in all_students if s == 'Absent']
                pdf.set_font("Arial", '', 11)
                pdf.cell(0, 8, f"Summary: Present: {len(present_students)} | Absent: {len(absent_students)}", ln=True)
                pdf.ln(5)

                def draw_student_table(title, students):
                    pdf.set_font("Arial", 'B', 12)
                    pdf.set_fill_color(220, 220, 220)
                    pdf.cell(0, 8, title, border=1, fill=True, ln=True, align='C')
                    if not students:
                        pdf.set_font("Arial", '', 10)
                        pdf.cell(0, 8, "None", border=1, ln=True, align='C')
                    else:
                        pdf.set_font("Arial", 'B', 10)
                        col_widths = [130, 60]
                        headers = ["Student Name", "Roll Number"]
                        for i, h in enumerate(headers):
                            pdf.cell(col_widths[i], 10, h, border=1, fill=True, align='C')
                        pdf.ln()
                        pdf.set_font("Arial", '', 10)
                        for name, roll in students:
                            pdf.cell(col_widths[0], 10, name, border=1)
                            pdf.cell(col_widths[1], 10, str(roll), border=1, align='C')
                            pdf.ln()
                    pdf.ln(8)
                
                draw_student_table("Present Students", present_students)
                draw_student_table("Absent Students", absent_students)
            pdf.output(file_path)
            return file_path
        except Exception as e:
            messagebox.showerror("PDF Error", f"Could not generate consolidated PDF: {str(e)}")
            return None
        
    def generate_and_download_consolidated(self):
        """Generates a consolidated PDF and prompts the user to save it."""
        selected_date = self.cal.get_date()
        if not selected_date:
            messagebox.showerror("Error", "Please select a date from the calendar.")
            return
            
        pdf_path = self.create_consolidated_pdf(selected_date)
        
        if pdf_path:
            # Prompt user to save the file
            save_path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                initialfile=os.path.basename(pdf_path),
                filetypes=[("PDF files", "*.pdf")]
            )
            
            if save_path:
                try:
                    shutil.copy(pdf_path, save_path)
                    messagebox.showinfo("Success", f"Consolidated PDF report saved successfully to:\n{save_path}")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to save the file: {str(e)}")

    # def send_consolidated_pdf_email(self):
    #     """Generates and sends the consolidated PDF to the selected professor."""
    #     selected_date = self.cal.get_date()
    #     selected_professor = self.pr ofessor_email_var.get()
    #     selected_cc = self.cc_email_var.get()
        
    #     recipients = []
        
    #     if selected_professor and selected_professor != "Select Professor":
    #         professors_map = self.get_professors()
    #         recipients.append(professors_map.get(selected_professor))
        
    #     if selected_cc and selected_cc != "Select Class Coordinator":
    #         cc_map = self.get_class_coordinators()
    #         recipients.append(cc_map.get(selected_cc))
        
    #     recipients = [email for email in recipients if email] # Filter out None values

    #     if not selected_date:
    #         messagebox.showerror("Error", "Please select a date from the calendar.")
    #         return
            
    #     if not recipients:
    #         messagebox.showerror("Error", "Please select at least one recipient (Professor or Class Coordinator).")
    #         return
        
    #     # Generate the PDF
    #     pdf_path = self.create_consolidated_pdf(selected_date)

    #     if pdf_path:
    #         recipient_names = [name for name in [selected_professor, selected_cc] if name and name != "Select Professor" and name != "Select Class Coordinator"]

    #         confirmation_message = f"Are you sure you want to email the daily attendance report for {selected_date} to the following recipients?\n\n- {', '.join(recipient_names)}"
            
    #         if messagebox.askyesno("Confirm Send", confirmation_message):
    #             self.send_email_with_pdf(pdf_path, recipients)
    
    
    def send_email_with_pdf(self, pdf_path, recipients_emails):
        """Sends the generated PDF via email to the specified recipients."""
        if not pdf_path:
            return

        try:
            msg = EmailMessage()
            msg['Subject'] = f"Consolidated Attendance Report: {os.path.basename(pdf_path)}"
            msg['From'] = EMAIL_SENDER
            msg['To'] = ", ".join(recipients_emails)
            msg.set_content("Please find the daily attendance report attached.")

            with open(pdf_path, 'rb') as f:
                file_data = f.read()
                file_name = os.path.basename(pdf_path)
            
            msg.add_attachment(file_data, maintype='application', subtype='octet-stream', filename=file_name)

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                smtp.login(EMAIL_SENDER, EMAIL_PASSWORD)
                smtp.send_message(msg)

            messagebox.showinfo("Email Sent", f"PDF successfully sent to {', '.join(recipients_emails)}")

        except Exception as e:
            messagebox.showerror("Email Error", f"Could not send email: {str(e)}\n\n"
                                              "Please check your sender email and password.")
    # ------------ Staff & CR Management Functions ------------

    def refresh_professor_table(self):
        for row in self.professor_table.get_children():
            self.professor_table.delete(row)
        try:
            cursor.execute("SELECT id, name, email FROM professors ORDER BY name")
            for row in cursor.fetchall():
                self.professor_table.insert("", "end", values=row)
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch professors: {str(e)}")

    def refresh_cc_table(self):
        for row in self.cc_table.get_children():
            self.cc_table.delete(row)
        try:
            cursor.execute("SELECT id, name, email FROM class_coordinators ORDER BY name")
            for row in cursor.fetchall():
                self.cc_table.insert("", "end", values=row)
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch class coordinators: {str(e)}")

    def add_professor(self):
        name = self.professor_name_entry.get().strip()
        email = self.professor_email_entry.get().strip()
        if not name or not email:
            messagebox.showerror("Error", "Name and email are required!")
            return
        try:
            cursor.execute("INSERT INTO professors (name, email) VALUES (?, ?)", (name, email))
            conn.commit()
            messagebox.showinfo("Success", "Professor added successfully!")
            self.professor_name_entry.delete(0, tk.END)
            self.professor_email_entry.delete(0, tk.END)
            self.refresh_professor_table()
            self.populate_dynamic_dropdowns()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Professor with this name already exists!")
        except Exception as e:
            messagebox.showerror("Error", f"Database error: {str(e)}")

    def add_cc(self):
        name = self.cc_name_entry.get().strip()
        email = self.cc_email_entry.get().strip()
        if not name or not email:
            messagebox.showerror("Error", "Name and email are required!")
            return
        try:
            cursor.execute("INSERT INTO class_coordinators (name, email) VALUES (?, ?)", (name, email))
            conn.commit()
            messagebox.showinfo("Success", "Class Coordinator added successfully!")
            self.cc_name_entry.delete(0, tk.END)
            self.cc_email_entry.delete(0, tk.END)
            self.refresh_cc_table()
            self.populate_dynamic_dropdowns()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Class Coordinator with this name already exists!")
        except Exception as e:
            messagebox.showerror("Error", f"Database error: {str(e)}")

    def on_professor_select(self, event):
        selection = self.professor_table.selection()
        if selection:
            item = self.professor_table.item(selection[0])
            self.selected_professor_id = item['values'][0]

    def on_cc_select(self, event):
        selection = self.cc_table.selection()
        if selection:
            item = self.cc_table.item(selection[0])
            self.selected_cc_id = item['values'][0]

    def edit_professor(self):
        if not self.selected_professor_id:
            messagebox.showerror("Error", "Please select a professor to edit!")
            return
        
        new_name = simpledialog.askstring("Edit Professor", "Enter new name:")
        if new_name:
            new_email = simpledialog.askstring("Edit Professor", "Enter new email:")
            if new_email:
                try:
                    cursor.execute("UPDATE professors SET name=?, email=? WHERE id=?", (new_name, new_email, self.selected_professor_id))
                    conn.commit()
                    messagebox.showinfo("Success", "Professor updated successfully!")
                    self.refresh_professor_table()
                    self.populate_dynamic_dropdowns()
                except sqlite3.IntegrityError:
                    messagebox.showerror("Error", "A professor with this name already exists!")
                except Exception as e:
                    messagebox.showerror("Error", f"Database error: {str(e)}")
        self.selected_professor_id = None

    def edit_cc(self):
        if not self.selected_cc_id:
            messagebox.showerror("Error", "Please select a Class Coordinator to edit!")
            return
        
        new_name = simpledialog.askstring("Edit Class Coordinator", "Enter new name:")
        if new_name:
            new_email = simpledialog.askstring("Edit Class Coordinator", "Enter new email:")
            if new_email:
                try:
                    cursor.execute("UPDATE class_coordinators SET name=?, email=? WHERE id=?", (new_name, new_email, self.selected_cc_id))
                    conn.commit()
                    messagebox.showinfo("Success", "Class Coordinator updated successfully!")
                    self.refresh_cc_table()
                    self.populate_dynamic_dropdowns()
                except sqlite3.IntegrityError:
                    messagebox.showerror("Error", "A Class Coordinator with this name already exists!")
                except Exception as e:
                    messagebox.showerror("Error", f"Database error: {str(e)}")
        self.selected_cc_id = None

    def delete_professor(self):
        if not self.selected_professor_id:
            messagebox.showerror("Error", "Please select a professor to delete!")
            return
        
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this professor?"):
            try:
                cursor.execute("DELETE FROM professors WHERE id=?", (self.selected_professor_id,))
                conn.commit()
                messagebox.showinfo("Success", "Professor deleted successfully!")
                self.refresh_professor_table()
                self.populate_dynamic_dropdowns()
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete professor: {str(e)}")
        self.selected_professor_id = None

    def delete_cc(self):
        if not self.selected_cc_id:
            messagebox.showerror("Error", "Please select a Class Coordinator to delete!")
            return
        
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this Class Coordinator?"):
            try:
                cursor.execute("DELETE FROM class_coordinators WHERE id=?", (self.selected_cc_id,))
                conn.commit()
                messagebox.showinfo("Success", "Class Coordinator deleted successfully!")
                self.refresh_cc_table()
                self.populate_dynamic_dropdowns()
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete Class Coordinator: {str(e)}")
        self.selected_cc_id = None


# Main Application Logic
if __name__ == "__main__":
    setup_database()
    root = tk.Tk()
    app = AuthApp(root)
    root.mainloop()
