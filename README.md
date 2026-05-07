---
language:
  - ko
license: cc-by-4.0
task_categories:
  - question-answering
  - text-generation
task_ids:
  - web-navigation
  - instruction-following
tags:
  - web-agent
  - grounding
  - korean
  - mind2web
  - browser-automation
  - action-prediction
size_categories:
  - 1K<n<10K
pretty_name: Korean Online Mind2Web
dataset_info:
  description: Korean web navigation benchmark based on popular Korean websites
---

# Korean Online Mind2Web

한국의 주요 웹사이트를 대상으로 한 웹 에이전트 벤치마크 데이터셋입니다.
[Online Mind2Web](https://github.com/OSU-NLP-Group/Online-Mind2Web)의 한국어 버전으로,
한국 사용자 환경에 특화된 웹 탐색 태스크를 수집합니다.

> **A Korean web navigation benchmark dataset targeting the most popular Korean websites.**
> This is the Korean adaptation of [Online Mind2Web](https://arxiv.org/abs/2410.13232),
> collecting real-world web tasks grounded in Korean user contexts.

---

## Overview

| Attribute | Value |
|-----------|-------|
| Language | Korean (한국어) |
| Task Type | Web Navigation / Action Prediction |
| Action Space | Click, Type, Select, Scroll, Hover |
| Annotation | Human-verified task traces |
| Format | JSON (task + action sequence + screenshots) |
| License | CC BY 4.0 |

---

## Motivation

기존 Mind2Web 및 Online Mind2Web 데이터셋은 영어 기반의 서구권 웹사이트에 집중되어 있습니다.
한국은 고유한 웹 생태계(네이버, 카카오, 쿠팡 등)를 보유하고 있으며,
한국어 특유의 UI 패턴과 사용자 흐름이 존재합니다.
이 프로젝트는 한국어 웹 에이전트 연구를 위한 고품질 벤치마크를 제공합니다.

---

## Target Websites

한국에서 가장 많이 사용되는 웹사이트를 도메인별로 선정했습니다.

### Search & Portal
| Site | URL | Tasks |
|------|-----|-------|
| 네이버 | naver.com | 검색, 뉴스, 날씨 조회 |
| 다음 | daum.net | 검색, 메일, 뉴스 |

### E-Commerce
| Site | URL | Tasks |
|------|-----|-------|
| 쿠팡 | coupang.com | 상품 검색, 장바구니, 주문 |
| 네이버 쇼핑 | shopping.naver.com | 가격 비교, 상품 필터링 |
| 11번가 | 11st.co.kr | 상품 검색, 카테고리 탐색 |
| G마켓 | gmarket.co.kr | 딜 탐색, 상품 조회 |

### Finance & Banking
| Site | URL | Tasks |
|------|-----|-------|
| 토스 | toss.im | 송금, 계좌 조회, 혜택 확인 |
| 네이버페이 | pay.naver.com | 결제, 포인트 조회 |
| 카카오페이 | kakaopay.com | 결제 내역, 자산 현황 |
| 네이버 증권 | finance.naver.com | 주가 조회, 종목 검색 |

### Education & Reference
| Site | URL | Tasks |
|------|-----|-------|
| 네이버 지식백과 | terms.naver.com | 개념 검색, 항목 설명 확인 |
| 위키독스 | wikidocs.net | 문서 검색, 목차 확인 |
| KOCW | kocw.net | 공개 강의 검색, 강의 정보 확인 |
| EBS | ebs.co.kr | 학습 자료 검색, 대상 학년 확인 |
| 칸아카데미 | khanacademy.org | 학습 주제 검색, 핵심 주제 확인 |

### Maps & Local
| Site | URL | Tasks |
|------|-----|-------|
| 네이버 지도 | map.naver.com | 길찾기, 장소 검색, 리뷰 조회 |
| 카카오맵 | map.kakao.com | 경로 안내, 주변 검색 |

### Entertainment & Media
| Site | URL | Tasks |
|------|-----|-------|
| 네이버 웹툰 | comic.naver.com | 웹툰 탐색, 좋아요, 댓글 |
| 멜론 | melon.com | 음악 검색, 플레이리스트 |
| 왓챠 | watcha.com | 콘텐츠 검색, 평점 |
| 티빙 | tving.com | 프로그램 검색, 시청 |

### Government & Public
| Site | URL | Tasks |
|------|-----|-------|
| 정부24 | gov.kr | 민원 검색, 서비스 조회 |
| 건강보험공단 | nhis.or.kr | 보험료 조회, 자격 확인 |
| 국세청 홈택스 | hometax.go.kr | 세금 조회, 신고 안내 |

### Real Estate
| Site | URL | Tasks |
|------|-----|-------|
| 직방 | zigbang.com | 매물 검색, 필터링, 상세 조회 |
| 다방 | dabangapp.com | 지역별 매물 탐색 |
| 네이버 부동산 | land.naver.com | 아파트 시세 조회 |

### Job & Career
| Site | URL | Tasks |
|------|-----|-------|
| 잡코리아 | jobkorea.co.kr | 채용공고 검색, 지원 |
| 사람인 | saramin.co.kr | 기업 검색, 공고 필터링 |
| 원티드 | wanted.co.kr | 포지션 탐색, 지원 |

### Travel & Accommodation
| Site | URL | Tasks |
|------|-----|-------|
| 야놀자 | yanolja.co.kr | 숙소 검색, 예약 |
| 여기어때 | goodchoice.kr | 지역 탐색, 날짜 설정 |
| 네이버 항공 | flight.naver.com | 항공권 검색, 가격 비교 |

---

## Dataset Format

각 샘플은 하나의 태스크(task)와 이를 완수하기 위한 액션 시퀀스(action sequence)로 구성됩니다.

```json
{
  "task_id": "kr-coupang-001",
  "website": "coupang.com",
  "domain": "e-commerce",
  "task": "쿠팡에서 '무선 이어폰'을 검색하고 로켓배송 필터를 적용한 후 가장 높은 별점의 제품을 장바구니에 담아줘.",
  "task_en": "Search for 'wireless earphones' on Coupang, apply the Rocket Delivery filter, and add the highest-rated product to the cart.",
  "level": "medium",
  "actions": [
    {
      "step": 1,
      "action_type": "click",
      "element": "검색창",
      "value": null,
      "screenshot": "step_001.png"
    },
    {
      "step": 2,
      "action_type": "type",
      "element": "검색창",
      "value": "무선 이어폰",
      "screenshot": "step_002.png"
    },
    {
      "step": 3,
      "action_type": "click",
      "element": "검색 버튼",
      "value": null,
      "screenshot": "step_003.png"
    },
    {
      "step": 4,
      "action_type": "click",
      "element": "로켓배송 필터",
      "value": null,
      "screenshot": "step_004.png"
    },
    {
      "step": 5,
      "action_type": "click",
      "element": "별점순 정렬",
      "value": null,
      "screenshot": "step_005.png"
    },
    {
      "step": 6,
      "action_type": "click",
      "element": "첫 번째 상품 장바구니 담기",
      "value": null,
      "screenshot": "step_006.png"
    }
  ],
  "metadata": {
    "annotator": "human",
    "difficulty": "medium",
    "num_steps": 6,
    "collected_at": "2025-01-01",
    "browser": "Chrome 120"
  }
}
```

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `task_id` | string | 고유 태스크 식별자 (unique task ID) |
| `website` | string | 대상 웹사이트 도메인 |
| `domain` | string | 웹사이트 카테고리 |
| `task` | string | 한국어 태스크 명령어 |
| `task_en` | string | 영어 번역 (for cross-lingual research) |
| `level` | string | 난이도: `easy` / `medium` / `hard` |
| `actions` | list | 액션 시퀀스 |
| `actions[].action_type` | string | `click`, `type`, `select`, `scroll`, `hover` |
| `actions[].element` | string | 대상 UI 요소 설명 |
| `actions[].value` | string\|null | 입력값 (type 액션의 경우) |
| `actions[].screenshot` | string | 해당 스텝 스크린샷 파일명 |
| `metadata` | object | 수집 메타데이터 |

---

## Data Collection Pipeline

```
1. Task Design
   ├── 도메인별 대표 사용자 시나리오 정의
   ├── 난이도(easy/medium/hard) 분류
   └── 한국어 자연어 명령 작성

2. Trace Collection
   ├── Playwright 기반 브라우저 자동화
   ├── 각 스텝에서 스크린샷 캡처
   └── DOM 상태 및 액션 로깅

3. Human Verification
   ├── 어노테이터가 트레이스 검토
   ├── 오류 트레이스 제거 또는 수정
   └── 태스크 완수 여부 최종 확인

4. Post-processing
   ├── 개인정보 제거 (이메일, 전화번호 등)
   ├── 스크린샷 리사이즈 및 압축
   └── JSON 스키마 검증
```

---

## Statistics (Target)

| Split | # Tasks | # Websites | Avg Steps |
|-------|---------|------------|-----------|
| Train | 2,000 | 30 | 7.2 |
| Dev | 400 | 30 | 7.5 |
| Test | 600 | 30 | 7.8 |
| **Total** | **3,000** | **30** | **7.4** |

---

## Comparison with Original Mind2Web

| Attribute | Mind2Web | Online Mind2Web | **Korean Online Mind2Web** |
|-----------|----------|-----------------|---------------------------|
| Language | English | English | **Korean** |
| Websites | 137 | 50 | **30 (Korean)** |
| Locale | US/Global | US/Global | **Korea** |
| Tasks | 2,350 | 1,000 | **3,000 (target)** |
| Execution | Offline | Online (live) | **Online (live)** |
| Screenshots | Partial | Full trace | **Full trace** |

---

## Usage

### Validate Task Definitions

`tasks/*.yaml` can be checked before collection or upload without mutating the
task files:

```bash
python scripts/validate_tasks.py
python scripts/validate_tasks.py --format json
python scripts/validate_tasks.py --strict
python scripts/validate_tasks.py --check-urls
```

Default validation is offline and performs schema, duplicate ID, distribution,
and reproducible-executability heuristic checks. `--check-urls` is the only mode
that performs network requests. `--strict` exits non-zero when any `error`,
`blocked`, or `warning` task remains.

### Load via HuggingFace Datasets

```python
from datasets import load_dataset

ds = load_dataset("junyeong-nero/korean-online-mind2web")

# 특정 도메인 필터링
ecommerce = ds["test"].filter(lambda x: x["domain"] == "e-commerce")

# 난이도별 필터링
hard_tasks = ds["test"].filter(lambda x: x["level"] == "hard")
```

### Evaluate a Web Agent

```python
from datasets import load_dataset

ds = load_dataset("junyeong-nero/korean-online-mind2web", split="test")

for task in ds:
    instruction = task["task"]          # 한국어 명령
    gold_actions = task["actions"]      # 정답 액션 시퀀스
    website = task["website"]

    # your agent prediction
    pred_actions = agent.run(instruction, website)

    # evaluate step-level accuracy
    score = evaluate(pred_actions, gold_actions)
```

---

## Evaluation Metrics

원본 Mind2Web과 동일한 메트릭을 사용합니다.

- **Step Success Rate (SSR)**: 각 스텝의 액션 타입 + 요소 정확도
- **Task Success Rate (TSR)**: 태스크 전체 완수 여부
- **Element Accuracy**: 클릭/타입 대상 요소 매칭 정확도
- **Action F1**: 예측 액션과 정답 액션의 F1 점수

---

## Limitations

- 웹사이트 UI는 시간에 따라 변경될 수 있어 수집 시점에 따라 재현성이 달라질 수 있습니다.
- 로그인이 필요한 태스크(결제, 주문 완료 등)는 샌드박스 계정을 활용하거나 해당 스텝 직전까지만 수집합니다.
- 현재 데스크탑 Chrome 브라우저 환경만 지원합니다. 모바일 환경은 향후 추가 예정입니다.

---

## Roadmap

- [x] 프로젝트 설계 및 대상 사이트 선정
- [ ] 태스크 명령어 초안 작성 (500개)
- [ ] Playwright 수집 파이프라인 구축
- [ ] 1차 데이터 수집 (1,000 tasks)
- [ ] 어노테이터 검증
- [ ] HuggingFace 업로드 (v0.1)
- [ ] 전체 3,000 태스크 수집
- [ ] 모바일 환경 지원
- [ ] 멀티모달 베이스라인 평가 (GPT-4o, Claude, Gemini)

---

## Citation

이 데이터셋을 사용할 경우 아래를 인용해 주세요.

```bibtex
@dataset{korean_online_mind2web_2025,
  title     = {Korean Online Mind2Web: A Korean Web Navigation Benchmark},
  author    = {Ju, Junyeong},
  year      = {2025},
  publisher = {HuggingFace},
  url       = {https://huggingface.co/datasets/junyeong-nero/korean-online-mind2web}
}
```

원본 Online Mind2Web 논문도 함께 인용해 주세요.

```bibtex
@article{online_mind2web_2024,
  title   = {Online Mind2Web: Distilling Web Agent Capabilities for Real-World Deployment},
  author  = {Xu, Tianci and Xie, Yuchen and Zheng, Danyang and Chen, Haopeng and Jiang, Zheng and Ji, Heng},
  journal = {arXiv preprint arXiv:2410.13232},
  year    = {2024}
}
```

---

## License

이 데이터셋은 [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) 라이선스를 따릅니다.

---

## Contributing

태스크 제안, 오류 신고, 새로운 웹사이트 추가 제안은 [Issues](https://github.com/junyeong-nero/korean-online-mind2web/issues)를 통해 해주세요.
