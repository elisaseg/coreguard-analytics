"""
Genera el archivo CSV 'transacciones.csv' que simula la base de datos
transaccional de la Fintech (fuente estructurada para el agente Pandas).
"""
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

N_ACCOUNTS = 40
N_TRANSACTIONS = 300

account_ids = [f"ACC-{1000 + i}" for i in range(N_ACCOUNTS)]
account_levels = {acc: random.choice(["Nivel 1", "Nivel 2", "Nivel 3"]) for acc in account_ids}

rows = []
start_date = datetime(2026, 6, 1)

for i in range(N_TRANSACTIONS):
    acc = random.choice(account_ids)
    level = account_levels[acc]
    date = start_date + timedelta(days=random.randint(0, 29), hours=random.randint(0, 23))

    # Montos: la mayoría normales, algunos outliers para simular exceso de límites
    if level == "Nivel 1":
        amount = round(np.random.gamma(2, 400), 2)  # media ~800 UDIS
        if random.random() < 0.12:  # 12% de transacciones "outlier"
            amount = round(random.uniform(2800, 6000), 2)
    elif level == "Nivel 2":
        amount = round(np.random.gamma(2, 1200), 2)
        if random.random() < 0.08:
            amount = round(random.uniform(9000, 15000), 2)
    else:
        amount = round(np.random.gamma(2, 3000), 2)

    failed_pin_attempts = np.random.choice([0, 0, 0, 1, 2, 3, 4, 5], p=[0.55, 0.15, 0.1, 0.08, 0.05, 0.04, 0.02, 0.01])
    fraud_alert = random.random() < 0.06 or failed_pin_attempts >= 5
    transaction_type = random.choice(["deposito", "retiro", "transferencia", "pago_tarjeta_virtual"])

    if failed_pin_attempts >= 5:
        status = "BLOQUEO_DEFINITIVO"
    elif failed_pin_attempts >= 3:
        status = "BLOQUEO_TEMPORAL"
    elif fraud_alert:
        status = "EN_REVISION"
    else:
        status = "ACTIVA"

    rows.append({
        "transaction_id": f"TX-{10000+i}",
        "account_id": acc,
        "account_level": level,
        "date": date.strftime("%Y-%m-%d %H:%M"),
        "transaction_type": transaction_type,
        "amount_udis": amount,
        "failed_pin_attempts": failed_pin_attempts,
        "fraud_alert": fraud_alert,
        "account_status": status,
    })

df = pd.DataFrame(rows)
df = df.sort_values("date").reset_index(drop=True)
df.to_csv("transacciones.csv", index=False)
print(f"CSV generado: transacciones.csv ({len(df)} filas, {df['account_id'].nunique()} cuentas)")
print(df.head())
