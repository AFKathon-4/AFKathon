# Data ownership — team 1
Sources: https://github.com/THU-KEG/MOOCCubeX ; https://github.com/metacademy/metacademy-application ; https://github.com/harrylclc/eaai17-cpr-recover . Verify actual availability, license, schemas and source version before downloading. Prefer small CS/math subsets. CPR-Recover is evaluation only. Keep raw/ and processed/ outside Git; commit scripts, manifest with source URL/version/license/checksum, small legally redistributable fixtures and reproducible import instructions. No data downloaded in bootstrap. Never label inferred edges as verified.

## 검토용 부분집합

- [MOOCCubeX](https://github.com/THU-KEG/MOOCCubeX#data)는 저장소에 GPL-3.0을 표시한다. 별도 호스트에서 제공하는 선수관계 파일의 재배포 조건은 확인이 필요하다. 확인한 수학·컴퓨터과학 파일은 중국어 개념명 `c1`, `c2`, 사람 주석 `ground_truth`, 모델 점수 `text_predict`, `graph_predict`가 포함된 JSON Lines다. 전처리는 원본 쌍과 주석을 보존하며 서비스의 방향이나 검증 상태를 부여하지 않는다.
- [Metacademy 애플리케이션](https://github.com/metacademy/metacademy-application)은 GPL-3.0이다. [별도 콘텐츠 저장소](https://github.com/metacademy/metacademy-content)는 CC BY-SA 3.0 US이며 영어 콘텐츠를 제공한다. 구형 콘텐츠 저장소의 `concepts/<tag>/{id,title,dependencies}.txt`를 사용해 수학·ML 개념을 추출한다. 의존 개념 목록은 원본 태그를 보존하며 AND 선수관계로 자동 가져오지 않는다.
- [CPR-Recover](https://github.com/harrylclc/eaai17-cpr-recover)는 CC BY-NC-SA 4.0이다. `cs_annotations.tsv`는 사람 주석, `cs_preqs.csv`는 다수결 선수관계다. 평가 후보로만 기록했다.

저장소 루트에서 아래 명령으로 재현할 수 있다. 샘플에 기록된 SHA-256은 처음 8,192바이트 기준이다.

```sh
mkdir -p datasets/raw
git clone https://github.com/metacademy/metacademy-content.git datasets/raw/metacademy
git -C datasets/raw/metacademy checkout 2654877392cea3857e9fa91ddf896a4a2f5361c8
python3 datasets/prepare_subset.py metacademy datasets/raw/metacademy chain_rule gradient backpropagation \
  --source https://github.com/metacademy/metacademy-content \
  --revision 2654877392cea3857e9fa91ddf896a4a2f5361c8 \
  --output datasets/processed/metacademy.json

math_url=https://lfs.aminer.cn/misc/moocdata/data/mooccube2/prerequisites/math.json
cs_url=https://lfs.aminer.cn/misc/moocdata/data/mooccube2/prerequisites/cs.json
curl -fLsS --range 0-8191 "$math_url" -o datasets/raw/mooccubex-math.sample
curl -fLsS --range 0-8191 "$cs_url" -o datasets/raw/mooccubex-cs.sample
python3 datasets/prepare_subset.py mooccubex datasets/raw/mooccubex-math.sample 梯度向量 矩阵的秩 \
  --source "$math_url" --revision range-0-8191 --partial-last-line \
  --output datasets/processed/mooccubex-math.json
python3 datasets/prepare_subset.py mooccubex datasets/raw/mooccubex-cs.sample 文件管理 并行编译 \
  --source "$cs_url" --revision range-0-8191 --partial-last-line \
  --output datasets/processed/mooccubex-cs.json
```

| 샘플 | SHA-256 |
| --- | --- |
| MOOCCubeX 수학 | `1c1460a05f80450959c45b0ea522a49f79a5a35dba5ee47fa8317d6efa6a0da6` |
| MOOCCubeX 컴퓨터과학 | `770c1e4d0c2f2ff14125c350c41ae4f4c047b098bc146779105d1eb68126e13b` |

## 서비스 그래프 및 PostgreSQL

서비스 카탈로그는 [OpenStax Calculus](https://openstax.org/books/calculus-volume-1/pages/3-6-the-chain-rule)와 [Deep Learning §6.5](https://www.deeplearningbook.org/contents/mlp.html)를 참조해 작성했다. 위에서 추출한 외부 후보 데이터는 검토용이다. 개념별 시간은 추정치다.

`DATABASE_URL`이 설정된 PostgreSQL 16 환경에서 `backend/` 디렉터리를 기준으로 실행한다. 버전이 동일한 그래프를 재실행하면 기존 기록을 재사용하고, 같은 버전에 내용이 달라지면 가져오기 트랜잭션이 실패한다. 그래프 API의 내장 카탈로그는 DB 없이도 실행된다.

```sh
alembic -c app/knowledge/alembic.ini upgrade head
python -m app.knowledge.storage
```

## 서비스 카탈로그 빌드 (`build_catalog.py`)

서비스는 내장 검증 카탈로그 외에 아래 데이터셋에서 지식 지도를 만든다. **AI로 그래프·문항을 생성하지 않는다.**

| 데이터셋 | 사용 필드 | 결과 파일 | Git |
|---|---|---|---|
| Metacademy content `2654877` (CC BY-SA 3.0) | 제목·요약·학습 목표·질문·의존성(이유)·교재 위치 | `backend/app/knowledge/data/metacademy.json` | 커밋(출처·라이선스 표기 포함, 동일 조건 변경 허락) |
| MOOCCubeX prerequisites (math/cs) | `ground_truth == 1`인 사람 주석 쌍만, 방향 c1 → c2 | `datasets/processed/mooccubex.json` | 커밋하지 않음(재배포 조건 미확인) |

```sh
git clone https://github.com/metacademy/metacademy-content.git datasets/raw/metacademy
git -C datasets/raw/metacademy checkout 2654877392cea3857e9fa91ddf896a4a2f5361c8
python3 datasets/build_catalog.py metacademy datasets/raw/metacademy --revision 2654877392cea3857e9fa91ddf896a4a2f5361c8

curl -fL https://lfs.aminer.cn/misc/moocdata/data/mooccube2/prerequisites/math.json -o datasets/raw/mooccubex-math.json
curl -fL https://lfs.aminer.cn/misc/moocdata/data/mooccube2/prerequisites/cs.json -o datasets/raw/mooccubex-cs.json
python3 datasets/build_catalog.py mooccubex datasets/raw/mooccubex-math.json datasets/raw/mooccubex-cs.json
```

- 예상 학습 시간: Metacademy 핵심 교재 구간 중 가장 짧은 구간의 쪽수 × 4분(10~60분, 5분 단위). 쪽수가 없으면 20분. MOOCCubeX는 20분 고정. 모두 추정치다.
- 진단·학습 확인 문항: 데이터의 학습 목표(goals)·질문(questions)을 그대로 쓴 **자기 평가** 문항이다.
- 한국어 표시명·검색어: `backend/app/knowledge/data/ko_aliases.json`(팀 작성, 95개 태그).
- 지도 크기: 목표에서 가까운 선수 개념부터 최대 15개(`MAX_NODES`).
