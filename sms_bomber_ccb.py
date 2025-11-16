# sms_bomber_ccb.py
# Based on user's uploaded file sms_bomber_ccb.py (for structure/reference). See filecite in chat.
import os
import time
import threading
import requests
import sys

PASSWORD = "ccb007"  # keep if you want password protection

MIN_AMOUNT = 1
MAX_AMOUpurposes
DEFAULT_TARGET = "http://127.0.0.1:8000/test"  # <-- safe default; change only to endpoints you control
THREADS = 4
REQUESTS_PER_THREAD_PER_SEC = 1  # per-thread rate (1 req/sec)

sent_count = 0
failed_count = 0
lock = threading.Lock()
stop_event = threading.Event()

def banner():
    os.system("clear")
    print(r"""\033[1;32m
__  __           _____ _    _ __  __  __      __     _____   ____  _____  
 |  \/  |   /\    / ____| |  | |  \/  | \ \    / /\   |_   _| |  _ \|  __ \ 
 | \  / |  /  \  | (___ | |  | | \  / |  \ \  / /  \    | |   | |_) | |  | |
 | |\/| | / /\ \  \___ \| |  | | |\/| |   \ \/ / /\ \   | |   |  _ <| |  | |
 | |  | |/ ____ \ ____) | |__| | |  | |    \  / ____ \ _| |_  | |_) | |__| |
 |_|  |_/_/    \_\_____/ \____/|_|  |_|     \/_/    \_\_____| |____/|_____/
                                                        
  SAFE Masum Vai BD TESTER (no external APIs)
\033[0m""")

def password_prompt():
    if not PASSWORD:
        return
    print("\033[1;31m[!] This tool is password protected.\033[0m")
    pw = input("Enter password: ")
    if pw != PASSWORD:
        print("\033[1;31m[-] Incorrect Password. Exiting...\033[0m")
        exit()
    print("\033[1;32m[+] Access Granted!\033[0m")
    time.sleep(0.8)

def validate_amount(n):
    if n < MIN_AMOUNT:
        print(f"\033[1;31m[-] Minimum allowed is {MIN_AMOUNT}.\033[0m")
        return False
    if n > MAX_AMOUNT:
        print(f"\033[1;31m[-] Maximum allowed is {MAX_AMOUNT}.\033[0m")
        return False
    return True

def input_watcher():
    # typing 'stop' and Enter will stop the run
    while not stop_event.is_set():
        try:
            line = sys.stdin.readline()
            if not line:
                break
            if line.strip().lower() == "stop":
                print("\n[!] Stop command received. Stopping...")
                stop_event.set()
                break
        except Exception:
            stop_event.set()
            break

def status_printer(interval=1.0):
    prev = 0
    while not stop_event.is_set():
        time.sleep(interval)
        with lock:
            current = sent_count
            failed = failed_count
        per_sec = (current - prev) / interval
        prev = current
        print(f"[STATUS] Sent: {current} | Failed: {failed} | Rate: {per_sec:.1f} req/s")

def safe_request(session, url, method="GET", **kwargs):
    global sent_count, failed_count
    try:
        if method.upper() == "GET":
            r = session.get(url, timeout=5, **kwargs)
        else:
            r = session.post(url, timeout=5, **kwargs)
        # Only for testing — we consider any HTTP response a "sent" for counter purposes
        with lock:
            sent_count += 1
        return r
    except Exception as e:
        with lock:
            failed_count += 1
        return None

def worker(thread_id, target_url, per_thread_rps, requests_to_send, start_event):
    session = requests.Session()
    delay = 1.0 / max(per_thread_rps, 1)
    sent_by_thread = 0
    # wait until all workers ready (optional)
    start_event.wait()
    while not stop_event.is_set() and sent_by_thread < requests_to_send:
        # Example safe sequence: call /fast then /normal on the local server (or just /test)
        safe_request(session, target_url)  # GET default
        sent_by_thread += 1
        # sleep in small increments to be responsive to stop_event
        slept = 0.0
        while slept < delay and not stop_event.is_set():
            time.sleep(0.1)
            slept += 0.1

def start_test(target=DEFAULT_TARGET):
    global sent_count, failed_count
    # Ask for amount (total requests to send across all threads)
    try:
        amount = int(input(f"Enter total requests to send ({MIN_AMOUNT}-{MAX_AMOUNT}): ").strip())
    except:
        print("Invalid number. Exiting.")
        return
    if not validate_amount(amount):
        return

    # ask threads
    try:
        tcount = int(input(f"Enter number of threads (1-20, default {THREADS}): ").strip() or THREADS)
    except:
        tcount = THREADS
    tcount = max(1, min(20, tcount))

    # distribute the amount across threads (evenly)
    per_thread = amount // tcount
    remainder = amount % tcount
    per_thread_list = [per_thread + (1 if i < remainder else 0) for i in range(tcount)]

    print(f"[INFO] Target: {target}")
    print(f"[INFO] Threads: {tcount}, Requests per thread: {per_thread_list}")
    print("Type 'stop' + Enter anytime to cancel the run.")

    # reset counters
    with lock:
        sent_count = 0
        failed_count = 0

    stop_event.clear()
    start_event = threading.Event()

    threads = []
    for i in range(tcount):
        t = threading.Thread(target=worker, args=(i, target, REQUESTS_PER_THREAD_PER_SEC, per_thread_list[i], start_event), daemon=True)
        t.start()
        threads.append(t)

    # start input watcher and status threads
    iw = threading.Thread(target=input_watcher, daemon=True)
    iw.start()
    st = threading.Thread(target=status_printer, daemon=True)
    st.start()

    # start workers simultaneously
    start_event.set()

    try:
        # wait for worker threads to finish or stop_event
        for t in threads:
            while t.is_alive():
                if stop_event.is_set():
                    break
                t.join(timeout=0.5)
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt — stopping...")
        stop_event.set()

    # give small time for status thread to print final
    time.sleep(0.3)
    with lock:
        print(f"\n[FINAL] Total Sent: {sent_count} | Total Failed: {failed_count}")

def menu():
    while True:
        banner()
        print("\n\033[1;36m[1] Start Safe Test Run (localhost/test)\n[2] Exit\033[0m")
        choice = input("Select an option: ").strip()
        if choice == "1":
            target = input(f"Target URL (default {DEFAULT_TARGET}): ").strip() or DEFAULT_TARGET
            # Warning to user (explicit)
            print("\n\033[1;33mWARNING: This tool ONLY targets local/test endpoints you own. Do NOT point to third-party APIs.\033[0m")
            ok = input("Do you confirm you will ONLY test against your own local/test endpoint? (yes/no): ").strip().lower()
            if ok != "yes":
                print("Confirmation not provided. Returning to menu.")
                time.sleep(1)
                continue
            start_test(target)
            input("\nPress Enter to return to menu...")
        else:
            print("\033[1;31m[-] Exiting...\033[0m")
            break

if __name__ == "__main__":
    banner()
    password_prompt()
    menu()
