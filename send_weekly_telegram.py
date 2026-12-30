import subprocess
import sys
from notifications.telegram import send_message

print("Executando analise semanal da ESPN...")

result = subprocess.run(
    [sys.executable, "bot.py", "semanal"],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace"
)

if result.returncode != 0:
    print("ERRO ao executar a analise:")
    print(result.stderr)
    raise SystemExit(result.returncode)

report = result.stdout.strip()

if not report:
    print("A analise nao retornou nenhum relatorio.")
    raise SystemExit(1)

# Telegram aceita no maximo 4096 caracteres por mensagem.
# Dividimos em blocos menores para evitar falhas.
limit = 3900
parts = []

while len(report) > limit:
    cut = report.rfind("\n", 0, limit)
    if cut < 1:
        cut = limit
    parts.append(report[:cut])
    report = report[cut:].strip()

if report:
    parts.append(report)

print(f"Enviando {len(parts)} parte(s) ao Telegram...")

for part in parts:
    send_message("🏀 NBA FANTASY - RELATORIO SEMANAL\n\n" + part)

print("Relatorio enviado ao Telegram com sucesso!")
