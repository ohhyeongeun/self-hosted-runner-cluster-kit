# Dual-PC Hardware Profiles

이 디렉터리는 듀얼 PC 러너 구성의 **비식별 하드웨어 프로필**을 보관합니다. Device ID, Product ID, 호스트명 등 개인 식별 정보는 포함하지 않습니다.

| 프로필 | 모델 | CPU / RAM | GPU | 저장공간(여유) | 권장 라벨 | 동시 실행 | 역할 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `pc-a` | ASUS TUF Gaming FX505GM | i7-8750H @ 2.20 GHz / 16 GB (2667 MT/s) | NVIDIA GTX 1060 (6 GB VRAM) | 1.14 TB (~560 GB) | `pc-a,gpu,storage,heavy,experiment` | 1–2 | GPU 실험, Docker/WSL2, Lean 4.37.1 캐시, LaTeX, 대용량 데이터셋 |
| `pc-b` | Samsung 950QED | 12th Gen i5-1240P @ 1.70 GHz / 16 GB (5200 MT/s) | Intel Iris Xe (내장) | 238 GB (~35 GB) | `pc-b,cpu,fast-cpu,light,experiment` | 1 | 빠른 Python 단위 테스트, 수치 스크립트, 경량 Lean 검증 (**`--ephemeral` 필수**, Docker/대용량 캐시 지양, 작업 후 정리) |

## 메모리 제약 안내 (Rattle 관련)

- 두 PC 모두 **16 GB RAM** 환경입니다.
- 실험적 Rattle(`anthropics/rattle`) 직접 빌드는 **약 32 GiB RAM**과 긴 빌드 시간이 필요하므로, 두 머신에서는 **Python 및 Lean 4.37.1** 중심 워크로드를 권장합니다.
- `pc-b`는 여유 디스크 공간이 약 35 GB로 타이트하므로 `templates/workflows/dual-pc-profiled-jobs.yml`의 작업 후 정리(cleanup) 스텝과 `--ephemeral` 옵션을 반드시 유지하세요.
