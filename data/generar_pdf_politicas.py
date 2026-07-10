"""
Genera el documento PDF 'Manual de Cumplimiento y Seguridad' que usará
el agente CoreGuard Analytics como fuente RAG (no estructurada).
"""
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm

doc = SimpleDocTemplate(
    "politicas_cumplimiento.pdf",
    pagesize=letter,
    topMargin=2 * cm,
    bottomMargin=2 * cm,
)

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="H1", parent=styles["Heading1"], spaceAfter=12))
styles.add(ParagraphStyle(name="H2", parent=styles["Heading2"], spaceAfter=8, textColor=colors.HexColor("#1a3c6e")))
styles.add(ParagraphStyle(name="Body", parent=styles["Normal"], spaceAfter=10, leading=15))

story = []

# Portada
story.append(Paragraph("CoreGuard Analytics", styles["Title"]))
story.append(Paragraph("Manual Interno de Cumplimiento, Riesgo y Ciberseguridad", styles["H2"]))
story.append(Spacer(1, 12))
story.append(Paragraph(
    "Versión 1.0 · Uso interno · Fintech Regulada por la CNBV/Banxico (documento simulado con fines de portafolio)",
    styles["Body"],
))
story.append(PageBreak())

# 1. Política de Privacidad
story.append(Paragraph("1. Política de Privacidad de Datos", styles["H1"]))
story.append(Paragraph(
    "Toda la información personal y financiera de los usuarios (nombre, CURP, RFC, historial "
    "transaccional y datos biométricos) se considera dato sensible bajo la Ley Federal de "
    "Protección de Datos Personales en Posesión de los Particulares (LFPDPPP). El acceso a esta "
    "información está restringido al personal autorizado de Riesgo, Cumplimiento y Auditoría. "
    "Cualquier consulta o cruce de datos personales con fines analíticos debe quedar registrada "
    "en la bitácora de auditoría interna (log de accesos).",
    styles["Body"],
))
story.append(Paragraph(
    "Los datos de clientes no podrán compartirse con terceros sin consentimiento expreso, salvo "
    "requerimiento de autoridad competente (UIF, CNBV, Banxico) en el marco de la Ley Antilavado.",
    styles["Body"],
))

# 2. Prevención de Fraudes
story.append(Paragraph("2. Prevención y Gestión de Fraudes", styles["H1"]))
story.append(Paragraph(
    "El sistema de monitoreo transaccional genera una 'alerta de fraude' (fraud_alert = TRUE) "
    "cuando detecta patrones como: (a) más de 3 transacciones en menos de 5 minutos desde "
    "ubicaciones distintas, (b) montos que superan 3 veces el promedio histórico del usuario, "
    "o (c) transacciones hacia cuentas previamente reportadas como sospechosas.",
    styles["Body"],
))
story.append(Paragraph(
    "Protocolo de actuación ante una alerta de fraude confirmada:",
    styles["Body"],
))
story.append(Paragraph(
    "Paso 1: Congelar temporalmente la cuenta (estado = 'EN_REVISION'). "
    "Paso 2: Notificar al usuario por el canal registrado. "
    "Paso 3: El analista de Riesgo debe documentar el caso en un plazo máximo de 24 horas. "
    "Paso 4: Si se confirma el fraude, la cuenta pasa a estado 'BLOQUEADA' y se reporta a la UIF "
    "si el monto supera 50,000 UDIS acumuladas en el mes.",
    styles["Body"],
))

# 3. Límites de depósito en UDIS
story.append(Paragraph("3. Límites Regulatorios de Depósito en UDIS", styles["H1"]))
story.append(Paragraph(
    "De acuerdo con la clasificación de cuentas simplificadas de bajo riesgo (Disposiciones de "
    "Banxico para Cuentas de Nivel Básico), los límites mensuales de depósito por nivel de cuenta "
    "son los siguientes:",
    styles["Body"],
))

data = [
    ["Nivel de Cuenta", "Límite mensual de depósitos (UDIS)", "Requiere validación adicional"],
    ["Nivel 1 (Básica)", "3,000 UDIS", "No"],
    ["Nivel 2 (Intermedia)", "10,000 UDIS", "Sí, KYC simplificado"],
    ["Nivel 3 (Avanzada / Full KYC)", "Sin límite regulatorio especial", "Sí, KYC completo"],
]
table = Table(data, colWidths=[5.5 * cm, 6 * cm, 5.5 * cm])
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3c6e")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
]))
story.append(table)
story.append(Spacer(1, 12))
story.append(Paragraph(
    "Cualquier cuenta de Nivel 1 que supere las 3,000 UDIS acumuladas en depósitos dentro de un "
    "mismo mes calendario debe marcarse automáticamente para revisión manual del equipo de "
    "Cumplimiento, independientemente de si generó o no una alerta de fraude.",
    styles["Body"],
))

# 4. Ciberseguridad
story.append(Paragraph("4. Política de Ciberseguridad y Accesos", styles["H1"]))
story.append(Paragraph(
    "Protocolo ante intentos fallidos de PIN o contraseña: al registrarse 3 intentos fallidos "
    "consecutivos en un lapso de 15 minutos, el sistema debe: "
    "Paso 1: Bloquear temporalmente el acceso a la tarjeta o cuenta (estado = 'BLOQUEO_TEMPORAL'). "
    "Paso 2: Enviar notificación push y SMS al titular. "
    "Paso 3: Solicitar verificación de identidad (OTP + pregunta de seguridad) para desbloquear. "
    "Paso 4: Si se registran 5 intentos fallidos o más en 24 horas, el estado debe escalar a "
    "'BLOQUEO_DEFINITIVO' y el caso se turna al equipo de Ciberseguridad para investigación.",
    styles["Body"],
))
story.append(Paragraph(
    "Las tarjetas virtuales inactivas por más de 90 días deben marcarse como 'INACTIVA' y "
    "revisarse trimestralmente por el equipo de Auditoría.",
    styles["Body"],
))

# 5. Roles
story.append(Paragraph("5. Roles y Responsabilidades", styles["H1"]))
story.append(Paragraph(
    "Equipo de Riesgo: monitorea límites de depósito y patrones transaccionales. "
    "Equipo de Cumplimiento: valida que las operaciones respeten la normativa vigente (UDIS, KYC, "
    "reportes a UIF). "
    "Equipo de Auditoría: revisa trimestralmente los casos documentados y el cumplimiento de los "
    "protocolos descritos en este manual.",
    styles["Body"],
))

doc.build(story)
print("PDF generado: politicas_cumplimiento.pdf")
