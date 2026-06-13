#!/usr/bin/env python3
import time
import sys
import os
import json
import signal
import termios
import tty
import select
from datetime import datetime, date

SESSION_FILE = os.path.join(os.path.dirname(__file__), "sessions.json")

WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
POMODOROS_BEFORE_LONG = 4

GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"
CLEAR  = "\033[2J\033[H"

def load_sessions():
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE) as f:
            return json.load(f)
    return []

def save_session(session_type, duration_min, completed):
    sessions = load_sessions()
    sessions.append({
        "date": str(date.today()),
        "time": datetime.now().strftime("%H:%M"),
        "type": session_type,
        "duration": duration_min,
        "completed": completed,
    })
    with open(SESSION_FILE, "w") as f:
        json.dump(sessions, f, indent=2)

def today_stats():
    today = str(date.today())
    sessions = load_sessions()
    today_sessions = [s for s in sessions if s["date"] == today]
    completed_pomodoros = sum(1 for s in today_sessions if s["type"] == "work" and s["completed"])
    total_focus_min = sum(s["duration"] for s in today_sessions if s["type"] == "work" and s["completed"])
    return completed_pomodoros, total_focus_min

def progress_bar(elapsed, total, width=40):
    ratio = min(elapsed / total, 1.0)
    filled = int(ratio * width)
    bar = "█" * filled + "░" * (width - filled)
    pct = int(ratio * 100)
    return bar, pct

def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"

def kbhit(timeout=0):
    r, _, _ = select.select([sys.stdin], [], [], timeout)
    return bool(r)

def getch():
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

def bell():
    sys.stdout.write("\a")
    sys.stdout.flush()

def draw(phase, phase_color, remaining, total, pomodoro_num, paused, task_name):
    bar, pct = progress_bar(total - remaining, total)
    elapsed_str = format_time(total - remaining)
    remain_str  = format_time(remaining)
    pomos, focus_min = today_stats()

    dots = ""
    for i in range(POMODOROS_BEFORE_LONG):
        dots += (f"{GREEN}●{RESET}" if i < (pomodoro_num - 1) % POMODOROS_BEFORE_LONG else f"{DIM}○{RESET}") + " "

    status = f"{YELLOW}⏸  PAUSED{RESET}" if paused else f"{phase_color}{BOLD}▶  {phase}{RESET}"

    print(CLEAR, end="")
    print(f"\n  {BOLD}🍅 Pomodoro Timer{RESET}\n")
    if task_name:
        print(f"  {DIM}Task:{RESET} {task_name}\n")
    print(f"  {status}")
    print(f"\n  {phase_color}{BOLD}{remain_str}{RESET}  {DIM}/ {format_time(total)} · elapsed {elapsed_str}{RESET}")
    print(f"\n  {phase_color}{bar}{RESET}  {pct}%\n")
    print(f"  Pomodoro #{pomodoro_num}   {dots}")
    print(f"\n  {DIM}Today:{RESET} {GREEN}{pomos} 🍅{RESET}  {CYAN}{focus_min} min focused{RESET}")
    print(f"\n  {DIM}[Space] pause/resume  [s] skip  [q] quit{RESET}")
    sys.stdout.flush()

def run_phase(phase, duration_min, pomodoro_num, task_name):
    color = GREEN if phase == "Work" else (CYAN if phase == "Short Break" else YELLOW)
    total = duration_min * 60
    remaining = total
    paused = False
    start = time.time()
    pause_start = None

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        while remaining > 0:
            draw(phase, color, remaining, total, pomodoro_num, paused, task_name)
            if kbhit(0.5):
                ch = sys.stdin.read(1)
                if ch == " ":
                    if paused:
                        paused = False
                        start = time.time() - (total - remaining)
                    else:
                        paused = True
                        pause_start = time.time()
                elif ch in ("s", "S"):
                    return "skip"
                elif ch in ("q", "Q"):
                    return "quit"
            if not paused:
                remaining = total - (time.time() - start)
                remaining = max(remaining, 0)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    bell(); bell()
    return "done"

def show_history():
    sessions = load_sessions()
    if not sessions:
        print("  기록 없음")
        return
    print(f"\n  {BOLD}최근 세션 기록{RESET}\n")
    for s in sessions[-10:][::-1]:
        icon = "🍅" if s["type"] == "work" else "☕"
        status = f"{GREEN}완료{RESET}" if s["completed"] else f"{RED}미완{RESET}"
        print(f"  {icon} {s['date']} {s['time']}  {s['type']:12s}  {s['duration']}min  {status}")
    print()

def main():
    print(CLEAR, end="")
    print(f"\n  {BOLD}🍅 Pomodoro Timer{RESET}\n")

    if "-h" in sys.argv or "--help" in sys.argv:
        print(f"  사용법: python3 pomodoro.py [작업이름]")
        print(f"  옵션:")
        print(f"    --history, --hist  세션 기록 보기")
        print(f"    -h, --help         도움말 보기")
        print()
        return

    if "--history" in sys.argv or "--hist" in sys.argv:
        show_history()
        return

    task_name = ""
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        task_name = " ".join(sys.argv[1:])
    else:
        print(f"  {DIM}집중할 작업 이름을 입력하세요 (엔터로 건너뛰기):{RESET} ", end="", flush=True)
        try:
            task_name = input().strip()
        except (EOFError, KeyboardInterrupt):
            task_name = ""

    pomodoro_num = 1

    def handle_sigint(sig, frame):
        print(f"\n\n  {YELLOW}중단되었습니다.{RESET}\n")
        sys.exit(0)
    signal.signal(signal.SIGINT, handle_sigint)

    while True:
        # Work phase
        result = run_phase("Work", WORK_MIN, pomodoro_num, task_name)
        completed = result == "done"
        save_session("work", WORK_MIN, completed)

        if result == "quit":
            break

        # Break phase
        if pomodoro_num % POMODOROS_BEFORE_LONG == 0:
            break_phase = "Long Break"
            break_min = LONG_BREAK_MIN
        else:
            break_phase = "Short Break"
            break_min = SHORT_BREAK_MIN

        print(CLEAR, end="")
        print(f"\n  {GREEN}{BOLD}🎉 Pomodoro #{pomodoro_num} 완료!{RESET}  {break_phase} 시작...\n")
        time.sleep(1.5)

        result = run_phase(break_phase, break_min, pomodoro_num, task_name)
        save_session("break", break_min, result == "done")

        if result == "quit":
            break

        pomodoro_num += 1

    pomos, focus_min = today_stats()
    print(f"\n  {BOLD}오늘 요약{RESET}  {GREEN}{pomos} 🍅{RESET}  {CYAN}{focus_min}분 집중{RESET}\n")

if __name__ == "__main__":
    main()
