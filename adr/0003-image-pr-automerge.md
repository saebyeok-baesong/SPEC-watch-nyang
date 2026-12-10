# 0003 이미지 PR 자동 병합

- 상태: 결정
- 날짜: 2026-12-09

## 배경

[0001](0001-repo-structure.md) 은 이미지 PR App 이 연 PR 을 사람이 리뷰하고 merge 하게 했다. 실제로는 SERVICE 를 병합할 때마다 누군가 INFRA 에 `images.yaml` 커밋을 손으로 올렸고, 그 사이 새 이미지는 ECR 에만 있었다. 설정이 함께 바뀌는 배포는 INFRA PR 을 먼저 넣고 SERVICE 를 나중에 병합하는 순서까지 지켜야 했다.

## 결정

이미지 PR App 이 연 PR 은 INFRA 의 필수 검사 `image-pr-guard` 가 통과하면 auto-merge 로 사람 리뷰 없이 들어간다. 검사는 PR 이 자기 앱 묶음의 범위만 바꿨는지 본다.

- 바뀐 파일은 `gitops/apps/images.yaml` 과 그 묶음의 설정 파일(매무새는 `gitops/maemusae/app-config.yaml`)뿐이다
- `images.yaml` 은 자기 앱 줄만, 값은 계정 ECR 의 같은 이름 저장소 digest 다. 앱 추가·삭제, 주석과 빈 줄 변경은 안 된다
- 설정 파일은 `KEY: "값"` 줄만이다. 비밀로 보이는 키와 INFRA 가 정한 키는 넣을 수 없다. 비밀은 Secrets Manager 로 간다
- 묶음은 PR 브랜치 `image/<묶음>/<커밋>` 으로 정한다

이미지 PR App 은 여전히 ruleset 을 우회하지 않는다. 필수 검사를 통과해야만 merge 된다.

## 결과

- SERVICE 를 병합하면 이미지와 앱 설정이 한 INFRA 커밋으로 `main` 에 들어간다. 클러스터가 켜져 있으면 Argo CD 가 바로 배포하고, 꺼져 있으면 다음 기동 때 그 버전으로 뜬다
- 배포 이력은 그대로 `images.yaml` 커밋이라 롤백 봇의 읽는 방법은 바뀌지 않는다
- 나쁜 이미지는 사람 리뷰 없이 나간다. 장애 경보와 롤백 PR 이 그 뒤를 받친다
- 비밀, AWS 자원, INFRA 가 정한 설정은 지금처럼 INFRA PR 로 바꾼다
