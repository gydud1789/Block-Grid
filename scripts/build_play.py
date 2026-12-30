#!/usr/bin/env python3
"""docs/play/index.html (원스토어 Web · AI Games 배포용) 빌드 스크립트.

www/index.html 을 바탕으로 원스토어 H5 Game SDK v1.2.0 연동 + 초기 로딩 경량화
(BGM preload=metadata, 로비 BGM 선로딩 제거)만 더해 docs/play/index.html 을 만든다.

· AdMob 래퍼는 Android 네이티브에서만 동작하므로 웹(원스토어)에서는 아무 영향이 없다.
· 사용: python3 scripts/build_play.py   (저장소 루트에서 실행)
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "www" / "index.html"
OUT = ROOT / "docs" / "play" / "index.html"

ONESTORE_SDK = """<!-- 원스토어 H5 Game SDK v1.2.0 (Web · AI Games) : createSDK → initializeAsync → setLoadingProgress → startGameAsync -->
<script type="module">
  import { createSDK } from "https://h5sdk.onestore.net/lib/v1.2.0/onestore-h5-sdk.min.js";
  const oneSdk = createSDK();
  const oneBridge = { sdk: oneSdk, supported: false, ready: false, info: null };
  window.__onestore = oneBridge;
  (async () => {
    try {
      const info = await oneSdk.initializeAsync();
      if (!info || info.err) return; // 원스토어 호스트 밖(일반 브라우저)에서는 SDK 없이 그대로 실행
      oneBridge.supported = true;
      oneBridge.info = info;
      oneSdk.on("pause", () => window.dispatchEvent(new Event("onestore-pause")));
      oneSdk.on("resume", () => window.dispatchEvent(new Event("onestore-resume")));
      oneSdk.on("exit", () => window.dispatchEvent(new Event("onestore-exit")));
      oneSdk.setLoadingProgress(60);
      const finish = async () => {
        oneSdk.setLoadingProgress(100);
        try {
          await oneSdk.startGameAsync();
          oneBridge.ready = true;
          window.dispatchEvent(new Event("onestore-ready"));
        } catch (e) { console.warn("[onestore] startGameAsync 실패", e && e.reason, e && e.message); }
      };
      if (document.readyState === "complete") finish();
      else window.addEventListener("load", finish, { once: true });
    } catch (e) {
      console.warn("[onestore] initializeAsync 실패", e && e.reason, e && e.message);
    }
  })();
</script>
"""

ONESTORE_EVENTS = """// 원스토어 Web SDK 이벤트 — 광고·앱 전환 시 일시정지/복귀
window.addEventListener("onestore-pause", handleAppPause);
window.addEventListener("onestore-resume", handleAppResume);
window.addEventListener("onestore-exit", handleAppPause);
"""


def main() -> None:
    html = SRC.read_text(encoding="utf-8")

    if "</style>\n</head>" not in html:
        sys.exit("build_play: </style></head> 위치를 찾지 못했습니다")
    html = html.replace("</style>\n</head>", "</style>\n" + ONESTORE_SDK + "</head>", 1)

    reps = [
        ('  a.preload = "auto";\n', '  a.preload = "metadata";\n'),
        ('try { bgmLobby.load(); } catch (e) {}\n', ""),
        ('window.addEventListener("pageshow", handleAppResume);\n',
         'window.addEventListener("pageshow", handleAppResume);\n' + ONESTORE_EVENTS),
    ]
    for old, new in reps:
        if old not in html:
            sys.exit("build_play: 패치 대상이 없습니다: " + old[:60])
        html = html.replace(old, new, 1)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"built {OUT} ({len(html.encode('utf-8')):,} bytes)")


if __name__ == "__main__":
    main()
