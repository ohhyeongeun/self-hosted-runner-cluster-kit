# self-hosted-runner-cluster-kit

개인용 듀얼 PC(Linux / Windows)에서 **보안을 강화한 GitHub Actions Self-hosted Runner 병렬 작업 환경**을 바로 구성하기 위한 재사용 템플릿 저장소입니다. 실제 비밀 키·토큰은 일절 포함하지 않습니다.

> **중요 보안 경고**: 이 저장소는 템플릿을 공유하기 위한 **공개(public)** 저장소입니다. 실제 PC 러너는 반드시 본인 소유의 **비공개(private) 저장소**에만 등록하세요. 공개 저장소에 개인 PC 셀프 호스티드 러너를 연결하면 외부 PR을 통한 임의 코드 실행 위험이 발생합니다.

## 내 PC에서 바로 쓰는 3단계 빠른 시작

1. **비공개 저장소로 복제**: 이 템플릿을 GitHub에서 본인 계정의 **private** 저장소로 복제(fork 또는 mirror/push)합니다.
2. **워크플로 로컬 설치**: 아래 명령으로 `templates/workflows/*.yml`을 `.github/workflows/`에 복사한 뒤 커밋합니다.
   - Linux/macOS: `./scripts/install-workflows.sh`
   - Windows PowerShell: `.\scripts\install-workflows.ps1`
3. **양쪽 PC 러너 등록 및 첫 실행**:
   - PC-A: `setup-runner` 스크립트로 `--labels pc-a,experiment` 등록
   - PC-B: `setup-runner` 스크립트로 `--labels pc-b,experiment` 등록
   - GitHub Actions 탭에서 **Parallel Jobs (Self-Hosted Dual-PC Template)** → `Run workflow` (`workflow_dispatch`) 실행

## 듀얼 PC 아키텍처

```mermaid
flowchart LR
  GH["Private GitHub Repo (workflow_dispatch)"] --> J0["Shard 0 job (pc-a / experiment)"]
  GH --> J1["Shard 1 job (pc-b / experiment)"]
  J0 --> PCA["PC-A Self-Hosted Runner (non-root / ephemeral 권장)"]
  J1 --> PCB["PC-B Self-Hosted Runner (non-root / ephemeral 권장)"]
  PCA --> PY0["examples/run_shard.py (JSON 요약)"]
  PCB --> PY1["examples/run_shard.py (JSON 요약)"]
```

- `dedicated` 모드: `pc-a`, `pc-b` 라벨로 각 PC에 정확히 1개씩 샤드를 고정 배정합니다.
- `shared` 모드: 양쪽 PC가 공유하는 `experiment` 풀에 작업을 분배합니다.

## 포함된 구성 요소

| 경로 | 설명 |
| --- | --- |
| `templates/workflows/parallel-jobs.yml` | 듀얼 PC 병렬 샤드 실행용 보안 강화 워크플로 템플릿 |
| `templates/workflows/runner-healthcheck.yml` | 양쪽 러너 OS/CPU/Python/디스크 상태 점검 템플릿 |
| `templates/workflows/rattle-shard-check.yml` | 실험적·선택적 Linux x86-64 Rattle 환경 점검 템플릿 (`[self-hosted, linux, x64, rattle]`) |
| `scripts/setup-runner-linux.sh` | Linux용 러너 설치 도우미 (non-root 검사, `--ephemeral`, `--labels`, SHA-256 검증 안내, `systemd` 안내) |
| `scripts/setup-runner-windows.ps1` | Windows용 러너 설치 도우미 (최소 권한 경고, `--ephemeral`, `--labels`, SHA-256 검증) |
| `scripts/install-workflows.sh` / `.ps1` | `templates/workflows/*.yml`을 로컬 `.github/workflows/`로 복사 |
| `examples/run_shard.py` | Python 표준 라이브러리 기반 결정적 샤드 분할 예제 |
| `tests/test_run_shard.py` | 샤드 분할 로직 및 워크플로 보안 규칙 단위 테스트 |
| `experimental/rattle/` | 실험적·미컴파일 Rattle 참고 스텁/명세 ([주의 사항 참고](experimental/rattle/README.md)) |

## 왜 워크플로가 `templates/workflows/`에 있나요?

자동화된 GitHub 토큰/OAuth 환경에서 `workflow` 스코프가 없는 경우 `.github/workflows/` 경로에 직접 푸시할 때 `403` 오류가 발생할 수 있습니다. 그래서 이 저장소는 안전한 재사용을 위해 템플릿을 `templates/workflows/`에 기본 보관하며, 사용자는 아래 명령으로 직접 `.github/workflows/`에 복사해 활성화할 수 있습니다.

```bash
# Linux / macOS
mkdir -p .github/workflows && cp templates/workflows/*.yml .github/workflows/

# Windows PowerShell
New-Item -ItemType Directory -Force -Path .github\workflows | Out-Null
Copy-Item templates\workflows\*.yml .github\workflows\ -Force
```

## 러너 등록 예시 (비공개 저장소 전용)

**Linux (전용 비-루트 계정 권장):**

```bash
export RUNNER_TOKEN="<GITHUB_REGISTRATION_TOKEN>"
./scripts/setup-runner-linux.sh \
  --url "https://github.com/<YOU>/<YOUR_PRIVATE_REPO>" \
  --name "pc-a" \
  --labels "pc-a,experiment" \
  --sha256 "<OFFICIAL_SHA256>" \
  --ephemeral
```

**Windows PowerShell (최소 권한 표준 계정 권장):**

```powershell
$env:RUNNER_TOKEN = "<GITHUB_REGISTRATION_TOKEN>"
.\scripts\setup-runner-windows.ps1 `
  -RepoUrl "https://github.com/<YOU>/<YOUR_PRIVATE_REPO>" `
  -Name "pc-b" `
  -Labels "pc-b,experiment" `
  -Sha256 "<OFFICIAL_SHA256>" `
  -Ephemeral
```

## 로컬 테스트 실행

```bash
python3 -m unittest discover -s tests -v
```

`examples/run_shard.py` 단독 실행 예시:

```bash
python3 examples/run_shard.py --total-items 20 --shard-index 0 --total-shards 2 --run-label demo
```

## 실험적 Rattle 참고 스텁 안내

`experimental/rattle/`에는 샤드 분할 불변식을 표현한 **미컴파일 참고 스텁/명세**가 포함되어 있습니다. Rattle(`anthropics/rattle`)은 유지보수되지 않은 미감사 Linux x86-64 연구 프리뷰(약 32 GiB RAM 필요, 긴 빌드 시간, Windows 네이티브 미지원, Issue #281 미검증 경로 주의)이므로, 일상적인 병렬 실행에는 검증된 Python 표준 라이브러리 구현(`examples/run_shard.py`)을 사용하세요.

## 작성자 및 고지

- **Author**: 오현근 / Hyeon-Geun Oh
- **ORCID**: https://orcid.org/0009-0007-6327-2520
- **License**: [MIT](LICENSE)
- **AI-assistance disclosure**: 이 저장소의 초기 템플릿, 스크립트, 테스트 및 문서는 AI 어시스턴트의 도움을 받아 초안을 작성했으며, 사용 전 보안 설정 및 SHA-256 체크섬·토큰 관리를 직접 확인하시기 바랍니다.
