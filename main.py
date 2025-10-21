import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
import json
from urllib.parse import urlparse
import threading
import time

class APIClient:
    def __init__(self, root):
        self.root = root
        self.root.title("Python API Client")
        self.root.geometry("800x600")
        
        # Create main frame
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        
        self.create_widgets()
        self.create_history()
        
    def create_widgets(self):
        # URL Section
        ttk.Label(self.main_frame, text="URL:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.url_var = tk.StringVar(value="https://jsonplaceholder.typicode.com/posts")
        self.url_entry = ttk.Entry(self.main_frame, textvariable=self.url_var, width=60)
        self.url_entry.grid(row=0, column=1, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # HTTP Method
        ttk.Label(self.main_frame, text="Method:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.method_var = tk.StringVar(value="GET")
        method_combo = ttk.Combobox(self.main_frame, textvariable=self.method_var, 
                                   values=["GET", "POST", "PUT", "DELETE", "PATCH"], width=15)
        method_combo.grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # Send Button
        self.send_btn = ttk.Button(self.main_frame, text="Send Request", command=self.send_request)
        self.send_btn.grid(row=1, column=2, padx=5, pady=5)
        
        # Headers Section
        headers_frame = ttk.LabelFrame(self.main_frame, text="Headers", padding="5")
        headers_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        headers_frame.columnconfigure(1, weight=1)
        
        ttk.Label(headers_frame, text="Content-Type:").grid(row=0, column=0, sticky=tk.W)
        self.content_type_var = tk.StringVar(value="application/json")
        content_type_combo = ttk.Combobox(headers_frame, textvariable=self.content_type_var,
                                         values=["application/json", "application/x-www-form-urlencoded", 
                                                 "text/plain", "multipart/form-data"], width=20)
        content_type_combo.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        # Body Section
        body_frame = ttk.LabelFrame(self.main_frame, text="Request Body", padding="5")
        body_frame.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        body_frame.columnconfigure(0, weight=1)
        body_frame.rowconfigure(0, weight=1)
        self.main_frame.rowconfigure(3, weight=1)
        
        self.body_text = scrolledtext.ScrolledText(body_frame, height=8, width=80)
        self.body_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Pre-fill with sample JSON
        sample_json = {
            "title": "foo",
            "body": "bar",
            "userId": 1
        }
        self.body_text.insert("1.0", json.dumps(sample_json, indent=2))
        
        # Response Section
        response_frame = ttk.LabelFrame(self.main_frame, text="Response", padding="5")
        response_frame.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        response_frame.columnconfigure(0, weight=1)
        response_frame.rowconfigure(0, weight=1)
        self.main_frame.rowconfigure(4, weight=1)
        
        # Response info
        self.response_info = ttk.Label(response_frame, text="Status: Not sent")
        self.response_info.grid(row=0, column=0, sticky=tk.W)
        
        # Response body
        self.response_text = scrolledtext.ScrolledText(response_frame, height=12, width=80)
        self.response_text.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
    def create_history(self):
        # Create history sidebar
        self.history_frame = ttk.LabelFrame(self.main_frame, text="Request History", padding="5")
        self.history_frame.grid(row=0, column=4, rowspan=5, sticky=(tk.W, tk.E, tk.N, tk.S), padx=10)
        
        self.history_listbox = tk.Listbox(self.history_frame, width=25, height=20)
        self.history_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Bind double-click to load history
        self.history_listbox.bind('<Double-Button-1>', self.load_from_history)
        
        # Clear history button
        ttk.Button(self.history_frame, text="Clear History", 
                  command=self.clear_history).grid(row=1, column=0, pady=5)
        
        self.history = []
        
    def send_request(self):
        url = self.url_var.get().strip()
        method = self.method_var.get()
        
        if not url:
            messagebox.showerror("Error", "Please enter a URL")
            return
        
        # Validate URL
        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError("Invalid URL")
        except Exception:
            messagebox.showerror("Error", "Please enter a valid URL")
            return
        
        # Disable button during request
        self.send_btn.config(state='disabled')
        
        # Run in thread to avoid freezing GUI
        thread = threading.Thread(target=self._make_request, args=(url, method))
        thread.daemon = True
        thread.start()
        
    def _make_request(self, url, method):
        try:
            # Prepare headers
            headers = {
                'Content-Type': self.content_type_var.get()
            }
            
            # Prepare body data
            body_text = self.body_text.get("1.0", tk.END).strip()
            data = None
            
            if body_text and method in ["POST", "PUT", "PATCH"]:
                if self.content_type_var.get() == "application/json":
                    try:
                        data = json.loads(body_text)
                    except json.JSONDecodeError:
                        messagebox.showerror("Error", "Invalid JSON in request body")
                        return
                else:
                    data = body_text
            
            # Make request
            start_time = time.time()
            
            if method == "GET":
                response = requests.get(url, headers=headers)
            elif method == "POST":
                response = requests.post(url, json=data if isinstance(data, dict) else None, 
                                       data=data if not isinstance(data, dict) else None, 
                                       headers=headers)
            elif method == "PUT":
                response = requests.put(url, json=data, headers=headers)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers)
            elif method == "PATCH":
                response = requests.patch(url, json=data, headers=headers)
            
            end_time = time.time()
            response_time = round((end_time - start_time) * 1000, 2)  # Convert to ms
            
            # Update UI in main thread
            self.root.after(0, self._update_response, response, response_time, url, method)
            
        except requests.exceptions.RequestException as e:
            self.root.after(0, self._show_error, f"Request failed: {str(e)}")
        except Exception as e:
            self.root.after(0, self._show_error, f"Unexpected error: {str(e)}")
        finally:
            self.root.after(0, self._enable_button)
    
    def _update_response(self, response, response_time, url, method):
        # Update response info
        status_text = f"Status: {response.status_code} {response.reason} | Time: {response_time}ms | Size: {len(response.content)} bytes"
        self.response_info.config(text=status_text)
        
        # Format and display response
        try:
            # Try to parse as JSON for pretty printing
            response_json = response.json()
            formatted_response = json.dumps(response_json, indent=2)
        except ValueError:
            # If not JSON, display as text
            formatted_response = response.text
        
        self.response_text.delete("1.0", tk.END)
        self.response_text.insert("1.0", formatted_response)
        
        # Add to history
        history_entry = f"{method} {url} - {response.status_code}"
        self.history_listbox.insert(tk.END, history_entry)
        self.history.append({
            'url': url,
            'method': method,
            'status': response.status_code,
            'timestamp': time.strftime("%H:%M:%S")
        })
    
    def _show_error(self, error_message):
        self.response_info.config(text=f"Error: {error_message}")
        self.response_text.delete("1.0", tk.END)
        self.response_text.insert("1.0", error_message)
        messagebox.showerror("Request Failed", error_message)
    
    def _enable_button(self):
        self.send_btn.config(state='normal')
    
    def load_from_history(self, event):
        selection = self.history_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(self.history):
                history_item = self.history[index]
                self.url_var.set(history_item['url'])
                self.method_var.set(history_item['method'])
    
    def clear_history(self):
        self.history_listbox.delete(0, tk.END)
        self.history.clear()

def main():
    root = tk.Tk()
    app = APIClient(root)
    root.mainloop()

if __name__ == "__main__":
    main()
