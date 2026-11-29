"""Add Android 11+ visibility for installed text-to-speech engines."""
from pathlib import Path
import sys


ACTION = "android.intent.action.TTS_SERVICE"
QUERY = '''        <intent>
            <action android:name="android.intent.action.TTS_SERVICE" />
        </intent>
'''


def main() -> None:
    manifest_path = Path(sys.argv[1])
    manifest = manifest_path.read_text(encoding="utf-8")
    if ACTION in manifest:
        return

    closing_queries = "</queries>"
    if closing_queries in manifest:
        manifest = manifest.replace(closing_queries, QUERY + "    " + closing_queries, 1)
    else:
        marker = "    <application"
        if marker not in manifest:
            raise RuntimeError(f"Não encontrei o elemento <application> em {manifest_path}.")
        manifest = manifest.replace(
            marker,
            "    <queries>\n" + QUERY + "    </queries>\n" + marker,
            1,
        )

    manifest_path.write_text(manifest, encoding="utf-8")
    print(f"Consulta ao serviço TTS incluída em {manifest_path}.")


if __name__ == "__main__":
    main()
