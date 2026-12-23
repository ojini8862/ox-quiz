import tkinter as tk
from tkinter import messagebox   # 알림창
import json                      # 문제 저장/불러오기
import random                    # 문제 섞기
from pathlib import Path         # 파일 경로, 존재 확인
from tkinter import font
import ctypes
import threading
from google import genai
from google.genai import types
from pydantic import BaseModel
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("API_KEY")

UTF_8 = "utf-8"

class QuizItemSchema(BaseModel):
    sentence: str
    answer: str

def load_fonts():
    font_dir = Path(__file__).parent / "fonts"

    if font_dir.exists():
        for font_file in font_dir.glob("*.ttf"):
            ctypes.windll.gdi32.AddFontResourceExW(str(font_file), 0x10, 0)

# 퀴즈 클래스
class Quiz():
    def __init__(self, sentence, answer, wrong_count=0):
        self.sentence = sentence
        self.answer = answer
        self.wrong_count = wrong_count

# 앱 구성
class QuizApp:
    def __init__(self, root):
        self.root = root
        self.root.title("OX 퀴즈")
        self.root.geometry("1000x600+400+200")

        installed = [f for f in font.families() if "HEE" in f.upper() or "희" in f]
        print("감지된 폰트 이름:", installed)
        
        self.font_name = installed[0] if installed else "HEEJOY"
        self.btn_style = {"font": (self.font_name, 18, "bold"), "fg": "#4C0E69", "width": 15}

        self.file_path = Path(__file__).parent / "quiz_data.json"
        self.quizzes = self.load_quizzes()

        self.container = tk.Frame(self.root)
        self.container.pack(fill="both", expand=True)

        self.Title()

    def clear_screen(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def load_quizzes(self):
        if not self.file_path.exists():
            return []
        try:
            with open(self.file_path, "r", encoding=UTF_8) as f:
                data = json.load(f)
                return [Quiz(item["sentence"], item["answer"], item.get("wrong_count", 0)) for item in data]
        except (json.JSONDecodeError, KeyError):
            return []

    def save_quizzes(self):
        data = [{"sentence": q.sentence, "answer": q.answer, "wrong_count": q.wrong_count} for q in self.quizzes]
        with open(self.file_path, "w", encoding=UTF_8) as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    
    # 기본화면
    def Title(self):
        self.clear_screen()

        tk.Label(self.container, text="OX 퀴즈", font=(self.font_name, 32, "bold"), fg="#689AC9").pack(pady=30)

        tk.Button(self.container, text="문제 입력하기", command=self.add, **self.btn_style).pack(pady=5)
        tk.Button(self.container, text="문제 수정하기", command=self.manage_quiz, **self.btn_style).pack(pady=5)
        tk.Button(self.container, text="문제 풀이하기", command=self.quest, **self.btn_style).pack(pady=5)
        tk.Button(self.container, text="오답 풀이하기", command=self.re_quest, **self.btn_style).pack(pady=5)

    # 문제입력화면 (수동 입력 + AI 자동 생성)
    def add(self):
        self.clear_screen()

        # 1. 수동 입력 영역
        manual_frame = tk.LabelFrame(self.container, text=" 직접 문제 입력 ", font=(self.font_name, 14, "bold"), fg="#0A3D6D", padx=20, pady=10)
        manual_frame.pack(pady=15, padx=40, fill="x")

        self.quest_entry = tk.Entry(manual_frame, font=(self.font_name, 15), width=55)
        self.quest_entry.pack(pady=8)

        answer_frame = tk.Frame(manual_frame)
        answer_frame.pack()

        self.answer_var = tk.StringVar(value="O")
        tk.Radiobutton(answer_frame, text="O", variable=self.answer_var, value="O", font=(self.font_name, 18, "bold"), fg="blue").pack(side="left", padx=25)
        tk.Radiobutton(answer_frame, text="X", variable=self.answer_var, value="X", font=(self.font_name, 18, "bold"), fg="red").pack(side="left", padx=25)

        small_btn = self.btn_style | {"font": (self.font_name, 14, "bold"), "width": 12}
        tk.Button(answer_frame, text="직접 등록하기", command=self.submit_quiz, **small_btn).pack(side="left", padx=25)

        # 2. AI(제미나이) 자동 생성 영역
        ai_frame = tk.LabelFrame(self.container, text=" AI(제미나이) 문제 자동 생성 ", font=(self.font_name, 14, "bold"), fg="#4C0E69", padx=20, pady=15)
        ai_frame.pack(pady=10, padx=40, fill="x")

        input_row = tk.Frame(ai_frame)
        input_row.pack(pady=5)

        tk.Label(input_row, text="주제:", font=(self.font_name, 15, "bold")).pack(side="left", padx=5)
        self.topic_entry = tk.Entry(input_row, font=(self.font_name, 15), width=28)
        self.topic_entry.insert(0, "한국사 상식")
        self.topic_entry.pack(side="left", padx=10)

        tk.Label(input_row, text="문제 수:", font=(self.font_name, 15, "bold")).pack(side="left", padx=5)
        self.count_spinbox = tk.Spinbox(input_row, from_=1, to=20, width=5, font=(self.font_name, 15))
        self.count_spinbox.delete(0, tk.END)
        self.count_spinbox.insert(0, "5")
        self.count_spinbox.pack(side="left", padx=10)

        self.ai_btn = tk.Button(input_row, text="AI 문제 생성", command=self.start_ai_generation, **(small_btn | {"bg": "#EAE0F5"}))
        self.ai_btn.pack(side="left", padx=15)

        self.ai_status_label = tk.Label(ai_frame, text="원하는 주제와 개수를 입력하고 버튼을 누르세요.", font=(self.font_name, 12), fg="#555555")
        self.ai_status_label.pack(pady=5)

        # 3. 뒤로가기 버튼
        tk.Button(self.container, text="뒤로가기", command=self.return_back, **self.btn_style).pack(pady=15)

    def submit_quiz(self):
        sentence = self.quest_entry.get().strip()
        answer = self.answer_var.get()

        if not sentence:
            messagebox.showwarning("주의", "문제를 입력해주세요!")
            return

        new_quiz = Quiz(sentence, answer)
        self.quizzes.append(new_quiz)
        self.save_quizzes()

        messagebox.showinfo("완료!", "저장되었습니다.")
        self.quest_entry.delete(0, tk.END)
        self.answer_var.set("O")

    # [추가] AI 생성 버튼 클릭 시 실행
    def start_ai_generation(self):
        if not GEMINI_API_KEY or GEMINI_API_KEY == "여기에_API_키를_입력하세요":
            messagebox.showerror("API 키 오류", "코드 상단의 GEMINI_API_KEY 변수에 발급받은 키를 먼저 입력해주세요!")
            return

        topic = self.topic_entry.get().strip()
        if not topic:
            messagebox.showwarning("주의", "문제 주제를 입력해주세요!")
            return

        try:
            count = int(self.count_spinbox.get())
            if not (1 <= count <= 20):
                raise ValueError
        except ValueError:
            messagebox.showwarning("주의", "문제 수는 1~20 사이의 숫자로 입력해주세요!")
            return

        self.ai_btn.config(state="disabled")
        self.ai_status_label.config(text=f"제미나이가 '{topic}' 문제를 생성하고 있습니다... 잠시만 기다려주세요.", fg="#E67E22")

        thread = threading.Thread(target=self.fetch_ai_quizzes, args=(topic, count), daemon=True)
        thread.start()

    # [추가] 백그라운드에서 실제 Gemini API 호출
    def fetch_ai_quizzes(self, topic, count):
        try:
            client = genai.Client(api_key=api_key)
            prompt = (
                f"주제 '{topic}'에 관한 흥미롭고 정확한 OX 퀴즈 {count}개를 만들어주세요. "
                f"answer는 반드시 대문자 'O' 또는 'X' 중 하나만 넣으세요."
            )

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",  # <-- 3.5-flash-lite로 변경
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=list[QuizItemSchema],
                    temperature=0.7,
                    thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),  # <-- 최고 속도 설정
                ),
            )

            generated_list = json.loads(response.text)
            added_count = 0

            for item in generated_list:
                ans = item.get("answer", "").strip().upper()
                sent = item.get("sentence", "").strip()
                if sent and ans in ("O", "X"):
                    self.quizzes.append(Quiz(sent, ans))
                    added_count += 1

            self.save_quizzes()
            self.root.after(0, self.on_ai_success, added_count)

        except Exception as e:
            self.root.after(0, self.on_ai_error, str(e))

    # [추가] AI 생성 성공 처리
    def on_ai_success(self, added_count):
        self.ai_btn.config(state="normal")
        self.ai_status_label.config(text=f"완료! {added_count}개의 문제가 추가되었습니다.", fg="#27AE60")
        messagebox.showinfo("AI 문제 생성 완료", f"제미나이가 만든 {added_count}개의 문제가 저장되었습니다!")

    # [추가] AI 생성 실패 처리
    def on_ai_error(self, error_msg):
        self.ai_btn.config(state="normal")
        self.ai_status_label.config(text="문제 생성에 실패했습니다.", fg="#E74C3C")
        messagebox.showerror("AI 생성 오류", f"오류가 발생했습니다:\n{error_msg}")

    def return_back(self):
        self.clear_screen()
        self.Title()

    # 문제 수정 및 삭제
    def manage_quiz(self):
        self.clear_screen()
        self.selected_index = None

        tk.Label(self.container, text="문제 리스트", font=(self.font_name, 24, "bold"), fg="#0A3D6D").pack(pady=15)

        list_frame = tk.Frame(self.container)
        list_frame.pack(pady=6)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.quiz_listbox = tk.Listbox(
            list_frame, font=(self.font_name, 14), width=70, height=10,
            yscrollcommand=scrollbar.set, selectmode="single", exportselection=False
        )
        self.quiz_listbox.pack(side="left")
        scrollbar.config(command=self.quiz_listbox.yview)

        for i, q in enumerate(self.quizzes, start=1):
            self.quiz_listbox.insert(tk.END, f"{i}. [{q.answer}] {q.sentence} (오답: {q.wrong_count}회)")

        edit_frame = tk.Frame(self.container)
        edit_frame.pack(pady=15)

        self.edit_entry = tk.Entry(edit_frame, font=(self.font_name, 15), width=45)
        self.edit_entry.pack(side="left", padx=10)

        self.edit_answer_var = tk.StringVar(value="O")
        tk.Radiobutton(edit_frame, text="O", variable=self.edit_answer_var, value="O", font=(self.font_name, 16, "bold"), fg="blue").pack(side="left", padx=5)
        tk.Radiobutton(edit_frame, text="X", variable=self.edit_answer_var, value="X", font=(self.font_name, 16, "bold"), fg="red").pack(side="left", padx=5)

        self.quiz_listbox.bind("<<ListboxSelect>>", self.on_select_quiz)

        btn_frame = tk.Frame(self.container)
        btn_frame.pack(pady=15)

        small_btn = self.btn_style | {"width": 12}
        tk.Button(btn_frame, text="수정하기", command=self.update_quiz, **small_btn).pack(side="left", padx=10)
        tk.Button(btn_frame, text="삭제하기", command=self.delete_quiz, **small_btn).pack(side="left", padx=10)
        tk.Button(btn_frame, text="뒤로가기", command=self.return_back, **small_btn).pack(side="left", padx=10)

    def on_select_quiz(self, event):
        selection = self.quiz_listbox.curselection()
        if not selection:
            return
        self.selected_index = selection[0]
        selected_quiz = self.quizzes[self.selected_index]

        self.edit_entry.delete(0, tk.END)
        self.edit_entry.insert(0, selected_quiz.sentence)
        self.edit_answer_var.set(selected_quiz.answer)

    def update_quiz(self):
        if self.selected_index is None:
            messagebox.showwarning("주의", "수정할 문제를 목록에서 선택해주세요!")
            return

        new_sentence = self.edit_entry.get().strip()
        if not new_sentence:
            messagebox.showwarning("주의", "문제 내용을 입력해주세요!")
            return

        self.quizzes[self.selected_index].sentence = new_sentence
        self.quizzes[self.selected_index].answer = self.edit_answer_var.get()

        self.save_quizzes()
        messagebox.showinfo("완료", "문제가 수정되었습니다.")
        self.manage_quiz()

    def delete_quiz(self):
        if self.selected_index is None:
            messagebox.showwarning("주의", "삭제할 문제를 목록에서 선택해주세요!")
            return

        if messagebox.askyesno("확인", "정말 이 문제를 삭제하시겠습니까?"):
            del self.quizzes[self.selected_index]

            self.save_quizzes()
            messagebox.showinfo("완료", "문제가 삭제되었습니다.")
            self.manage_quiz()

    # 일반 문제 풀이 시작
    def quest(self):
        if not self.quizzes:
            messagebox.showinfo("알림", "등록된 문제가 없습니다. 먼저 문제를 입력해주세요!")
            return
        
        quiz_list = self.quizzes.copy()
        random.shuffle(quiz_list)
        self.start_quiz_session(quiz_list, is_wrong_mode=False)

    # 오답 문제 풀이 시작
    def re_quest(self):
        wrong_quizzes = [q for q in self.quizzes if q.wrong_count > 0]
        
        if not wrong_quizzes:
            messagebox.showinfo("알림", "틀린 문제가 없습니다! 훌륭해요!")
            return

        random.shuffle(wrong_quizzes)
        self.start_quiz_session(wrong_quizzes, is_wrong_mode=True)

    # 공통 문제 풀이 세션 세팅
    def start_quiz_session(self, quiz_list, is_wrong_mode):
        self.current_quiz_list = quiz_list
        self.current_idx = 0
        self.score = 0
        self.is_wrong_mode = is_wrong_mode
        self.show_question()

    # 문제 출제 화면 렌더링
    def show_question(self):
        self.clear_screen()

        if self.current_idx >= len(self.current_quiz_list):
            self.show_result()
            return

        current_quiz = self.current_quiz_list[self.current_idx]
        mode_title = "오답 집중 풀이" if self.is_wrong_mode else "OX 문제 풀이"

        header_text = f"{mode_title}  ({self.current_idx + 1} / {len(self.current_quiz_list)})"
        tk.Label(self.container, text=header_text, font=(self.font_name, 18, "bold"), fg="#689AC9").pack(pady=20)

        if current_quiz.wrong_count > 0:
            tk.Label(self.container, text=f"누적 오답: {current_quiz.wrong_count}회", font=(self.font_name, 13), fg="#E74C3C").pack()

        tk.Label(
            self.container, text=current_quiz.sentence,
            font=(self.font_name, 24, "bold"), wraplength=800, justify="center", height=4
        ).pack(pady=20)

        ox_frame = tk.Frame(self.container)
        ox_frame.pack(pady=10)

        tk.Button(
            ox_frame, text="O", font=(self.font_name, 36, "bold"),
            fg="white", bg="#3498DB", width=5, height=1,
            command=lambda: self.check_answer("O")
        ).pack(side="left", padx=40)

        tk.Button(
            ox_frame, text="X", font=(self.font_name, 36, "bold"),
            fg="white", bg="#E74C3C", width=5, height=1,
            command=lambda: self.check_answer("X")
        ).pack(side="left", padx=40)

        tk.Button(self.container, text="그만두기", command=self.return_back, font=(self.font_name, 14), width=12).pack(pady=30)
# 정답 판별 로직
    def check_answer(self, user_choice):
        current_quiz = self.current_quiz_list[self.current_idx]

        if user_choice == current_quiz.answer:
            self.score += 1
            if self.is_wrong_mode and current_quiz.wrong_count > 0:
                current_quiz.wrong_count -= 1
            self.save_quizzes()
            messagebox.showinfo("정답!", "정답입니다! ⭕")
        else:
            current_quiz.wrong_count += 1
            self.save_quizzes()
            messagebox.showerror("오답!", f"틀렸습니다! ❌\n정답은 [{current_quiz.answer}] 입니다.")

        self.current_idx += 1
        self.show_question()

    # 최종 결과 화면
    def show_result(self):
        self.clear_screen()
        total = len(self.current_quiz_list)

        tk.Label(self.container, text="퀴즈 완료!", font=(self.font_name, 32, "bold"), fg="#689AC9").pack(pady=40)
        tk.Label(self.container, text=f"총 {total}문제 중 {self.score}문제를 맞혔습니다!", font=(self.font_name, 22, "bold")).pack(pady=20)

        tk.Button(self.container, text="메인으로 돌아가기", command=self.return_back, **self.btn_style).pack(pady=30)

if __name__ == "__main__":
    load_fonts()
    root = tk.Tk()
    app = QuizApp(root)
    root.mainloop()