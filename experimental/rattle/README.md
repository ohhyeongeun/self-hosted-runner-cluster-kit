# Experimental Rattle Stubs (실험적·미컴파일 참고 스펙)

> **중요 고지**: 이 디렉터리의 `.rt` 및 `.antt` 파일은 **미컴파일 참고용 스텁/명세(uncompiled reference stubs/specs)**이며, 실제 Rattle 툴체인으로 컴파일하거나 형식 검증을 통과한 코드가 아닙니다.

## 왜 실험적 스텁으로만 제공하나요?

- Rattle (`anthropics/rattle`)은 **유지보수가 중단된 미감사(unmaintained, unaudited) Linux x86-64 연구 프리뷰**입니다.
- 로컬 빌드·실행 시 **약 32 GiB RAM**과 긴 빌드 시간이 필요하며, **Windows 네이티브 실행을 지원하지 않습니다**.
- 알려진 미검증 경로 이슈(**Issue #281**) 등 연구 프리뷰 단계의 제한 사항이 있습니다.
- 따라서 실제 양쪽 PC(Linux 및 Windows)에서 안전하게 실행·검증되는 핵심 코드는 Python 표준 라이브러리만 사용하는 [`examples/run_shard.py`](../../examples/run_shard.py)와 단위 테스트 [`tests/test_run_shard.py`](../../tests/test_run_shard.py)에 있습니다.

## 포함된 파일

| 파일 | 역할 |
| --- | --- |
| `shard_plan.rt` | 결정적 라운드로빈 샤드 분할(`item % shard_count`)을 표현한 미컴파일 스텁 |
| `shard_bounds.antt` | `0 <= shard_index < shard_count`, 비상호배타(disjoint) 분할, 비어 있지 않은 파티션 불변식 명세 스텁 |

## 선택적 워크플로 템플릿

별도로 격리된 Linux x86-64 Rattle 실행 환경을 직접 구축한 경우에만 `templates/workflows/rattle-shard-check.yml` 템플릿을 참고하세요. 이 워크플로는 `[self-hosted, linux, x64, rattle]` 라벨을 요구하며, 일반 `pc-a` / `pc-b` 러너에서는 실행되지 않습니다.
