# OX 퀴즈 프로그램

AI가 만들어 주는 문제를 O/X로 풀어 보는 파이썬 데스크톱 퀴즈 프로그램입니다.

<!-- 실행 화면을 캡처해 images/screenshot.png로 저장한 뒤, 아래 줄의 주석을 풀어 주세요. -->
<!-- ![실행 화면](images/screenshot.png) -->

## 주요 기능

- **AI 문제 생성**: Google Gemini API로 O/X 문제를 자동으로 생성
- **O/X 퀴즈 풀이**: 문제를 무작위로 섞어 출제하고 채점
- **오답 횟수 기록**: 문제마다 틀린 횟수를 기록
- **문제 저장/불러오기**: 문제를 JSON 파일로 관리

## 사용 기술

| 구분 | 기술 |
| --- | --- |
| 언어 | Python |
| 화면(GUI) | tkinter |
| AI 문제 생성 | Google Gemini API (`google-genai`) |
| AI 응답 형식 지정 | Pydantic |
| 데이터 저장 | JSON |
| API 키 관리 | python-dotenv |

## 실행 방법

> 글꼴을 불러올 때 Windows 기능을 사용하므로 Windows에서 실행해야 합니다.

### 1. 가상환경 만들기

프로젝트 폴더에서 명령 프롬프트(cmd)를 열고 입력합니다.

```
python -m venv .venv
.venv\Scripts\activate
```

### 2. 패키지 설치

```
python -m pip install google-genai pydantic python-dotenv
```

### 3. API 키 설정

[Google AI Studio](https://aistudio.google.com/)에서 API 키를 발급받은 뒤, 프로젝트 폴더에 `.env` 파일을 만들고 아래처럼 적습니다.

```
API_KEY=발급받은_키
```

`.env` 파일은 GitHub에 올리지 마세요.

### 4. 실행

```
python app.py
```

## 폴더 구조

```
self_prj/
├── app.py            # 프로그램 실행 파일
├── quiz_data.json    # 문제 데이터
├── fonts/            # 화면에 쓰는 글꼴
├── .env              # API 키 (직접 생성)
└── README.md
```



## 어려웠던 점
```
1. AI가 문제를 만드는 동안 화면이 멈춤 (threading)

AI 응답을 기다리는 동안 tkinter 창이 멈추는 문제가 있었습니다. API 호출을 별도 스레드로 분리해 문제를 생성하는 중에도 화면이 멈추지 않게 했습니다.

2. AI의 버전에 따라 진행속도에 따른 문제점이 있었습니다.

Gemini 모델 버전에 따라 문제 생성 속도가 크게 달랐습니다. 여러 모델로 같은 주제의 문제를 만들어 비교한 뒤, O/X 문제를 만들기에 품질이 충분하면서 응답이 빠른 모델을 선택했습니다.
```