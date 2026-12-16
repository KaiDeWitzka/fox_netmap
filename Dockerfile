# Zweistufiger Build auf uv-Basis (W0): Build-Stage installiert die gepinnten Pakete aus uv.lock,
# Runtime-Stage uebernimmt nur das venv + den App-Code. Basis-Images per Digest gepinnt.
FROM ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 AS uv
FROM python:3.14-slim@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e AS build

COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /build
COPY pyproject.toml uv.lock ./
# --frozen: nur exakt die in uv.lock festgelegten Pakete (Version + Hash) werden installiert.
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.14-slim@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e AS runtime

ARG VERSION=dev
LABEL org.opencontainers.image.title="fox_netmap" \
      org.opencontainers.image.description="Interaktive Netzwerkkarte des Heimnetzes" \
      org.opencontainers.image.source="https://github.com/KaiDeWitzka/fox_netmap" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${VERSION}"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Systempakete: kein apt-get upgrade (der Digest-Pin des Basis-Images waere wertlos,
# Aktualitaet kommt ueber Dependabot-Digest-Updates und den Trivy-Scan). Ausnahme: Pakete mit
# gefixtem CVE werden explizit genannt, damit apt die gefixte Version aus dem Repo installiert.
# Basis-Image 2026-12-16 erneuert (Digest 03d49e06...); login.defs bleibt auf 1:4.17.4-2, dort ist
# CVE-2026-150246 (HIGH, shadow-utils LPE via AccountsService) noch ungefixt - Fix 1:4.17.5-0+deb13u1
# wird unten explizit installiert (App nutzt login.defs nicht, Gate scannt das Image trotzdem vollstaendig).
# Basis-Image 2026-12-10 erneuert (Digest 38252129...): bringt libc-bin/libc6 2.41-12+deb13u6
# (CVE-2026-136270 HIGH, DSA-6693-1) und libzstd1 1.5.7+dfsg-1+deb13u1 (CVE-2026-124851) mit;
# openssl/libssl3t64/openssl-provider-legacy bleiben auf 3.5.10-1~deb13u1 gepinnt
# (CVE-2026-107494 + CVE-2026-124709 HIGH - Version im neuen Basis-Image identisch, Pin schadet nicht).
# libcap2-bin nur fuer setcap waehrend des Builds; danach wieder entfernt.
# ACHTUNG: iproute2 haengt von libcap2-bin ab - `apt-get purge libcap2-bin` wuerde iproute2
# als Reverse-Dependency MIT entfernen (im Image v1.5.0-v1.9.1 fehlte deshalb /usr/sbin/ip,
# WARN "ip route nicht ausfuehrbar"; dpkg verweigert das Purge sonst mit 'dependency problems').
# Daher: dpkg --purge --force-depends (entfernt NUR setcap/getcap; libcap2 bleibt als .so fuer ip
# erhalten) und danach kein autoremove mehr (der wuerde libcap2 als auto-Leftover entfernen und
# ip damit zur Laufzeit killen).
RUN apt-get -o Acquire::Retries=5 -o Acquire::http::Timeout=30 update \
    && apt-get -o Acquire::Retries=5 -o Acquire::http::Timeout=30 install -y --no-install-recommends \
       iputils-ping iputils-arping iproute2 snmp libcap2-bin \
       libzstd1 \
       login.defs=1:4.17.5-0+deb13u1 \
       openssl=3.5.10-1~deb13u1 libssl3t64=3.5.10-1~deb13u1 openssl-provider-legacy=3.5.10-1~deb13u1 \
    && setcap cap_net_raw+ep "$(readlink -f /bin/ping)" \
    && setcap cap_net_raw+ep "$(readlink -f "$(command -v arping)")" \
    && dpkg --purge --force-depends libcap2-bin \
    && rm -rf /var/lib/apt/lists/*

# Build bricht ab, wenn ein Scanner-Binary fehlt - so kann das nie wieder unbemerkt passieren
# (CI prueft zusaetzlich das gebaute Image, siehe .github/workflows/ci.yml).
# arping (iputils, nur NET_RAW per Datei-Capability wie ping) prueft bei MAC-Konflikten ARP vs TR-064,
# wer die IP gerade hat - per Broadcast, ohne den ARP-Cache des Hosts zu aendern.
RUN for b in ip ping snmpwalk arping; do \
      command -v "$b" >/dev/null 2>&1 || { echo "FEHLER: Binary '$b' fehlt im Runtime-Image" >&2; ls -la /usr/sbin /sbin 2>/dev/null >&2; exit 1; }; \
    done && echo "Scanner-Binaries ok: $(command -v ip) $(command -v ping) $(command -v snmpwalk) $(command -v arping)"

# Kein System-pip im Runtime-Image (Kai 2026-12-06, Python 3.14): pip bringt eigene Kopien von urllib3,
# msgpack und setuptools mit (pip/_vendor, Trivy HIGH), die App nutzt sie nie - sie laeuft aus dem fertigen
# venv der Build-Stage. Also pip samt ensurepip-Bundle entfernen (weniger Angriffsflaeche) und pruefen.
RUN /usr/local/bin/python3 -m pip uninstall -y --root-user-action=ignore pip \
    && rm -rf /usr/local/lib/python3*/ensurepip /usr/local/bin/pip /usr/local/bin/pip3* \
    && ! /usr/local/bin/python3 -c "import pip" 2>/dev/null \
    && echo "System-pip entfernt"

# Unprivilegierter App-Benutzer (feste IDs, damit Bind-Mounts vorhersehbar sind)
RUN groupadd --system --gid 10001 netmap \
    && useradd --system --uid 10001 --gid 10001 --no-create-home --home-dir /tmp --shell /usr/sbin/nologin netmap

WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH"

COPY --from=build /build/.venv /app/.venv
COPY app ./app
COPY docker/entrypoint.sh /usr/local/bin/fox-entrypoint
RUN chmod 0755 /usr/local/bin/fox-entrypoint \
    && mkdir -p /data && chown 10001:10001 /data

ENV NETZ_DATA_DIR=/data
VOLUME ["/data"]
EXPOSE 8399

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-m", "app", "health"]

# Startet als root nur, um Volume-Rechte zu korrigieren; der Entrypoint wechselt sofort auf UID 10001.
ENTRYPOINT ["fox-entrypoint"]
CMD ["web"]
