# 🍅 Pomodoro Timer

터미널에서 실행하는 뽀모도로 타이머입니다.

## 기능

- 25분 집중 / 5분 휴식 / 15분 긴 휴식 사이클
- 진행 바와 남은 시간 표시
- 오늘의 집중 통계 (완료된 뽀모도로 수, 총 집중 시간)
- 세션 기록 저장 및 조회
- 스페이스바로 일시정지/재개

## 사용법

```bash
# 기본 실행
python3 pomodoro.py

# 작업 이름과 함께 실행
python3 pomodoro.py "보고서 작성"

# 세션 기록 보기
python3 pomodoro.py --history
```

## 키 조작

| 키 | 동작 |
|---|---|
| `Space` | 일시정지 / 재개 |
| `s` | 현재 단계 건너뛰기 |
| `q` | 종료 |

## 설정

파일 상단의 상수를 수정해 시간을 조정할 수 있습니다:

```python
WORK_MIN = 25               # 집중 시간 (분)
SHORT_BREAK_MIN = 5         # 짧은 휴식 (분)
LONG_BREAK_MIN = 15         # 긴 휴식 (분)
POMODOROS_BEFORE_LONG = 4   # 긴 휴식 전 뽀모도로 횟수
```

## 요구사항

Python 3.6 이상, macOS / Linux (termios 사용)
