from app.demo.texts.base import Texts

TEXTS = Texts(
    flagship="Flagship Zúrich",
    window_campaign="Campaña de escaparate",
    menu_glassware="Copas para la carta",
    lobby_lights="Luces del vestíbulo",
    showroom_milan="Showroom Milán",
    retainer="Contrato anual 2027",
    summer_terrace="Terraza de verano",
    atelier_paris="Atelier París",
    lost_deal="Reforma de oficinas",
    pendant_lamp="Lámpara colgante",
    glass_panel="Panel de vidrio",
    installation_day="Día de instalación",
    maintenance="Mantenimiento de luces",
    spring_window="Escaparate de primavera",
    tasks=(
        "Llamar a Elena por la entrega del flagship",
        "Enviar el presupuesto revisado a Porto & Co",
        "Preparar la visita técnica en Zúrich",
        "Pedir a Sofia el horario de apertura",
        "Reservar el envío de las muestras",
        "Agradecer a Jonas la recomendación",
        "Medir el techo del vestíbulo",
        "Confirmar el equipo de instalación",
        "Encargar los paneles de vidrio",
        "Retomar el contacto con Lumen Studio",
        "Revisar el contrato de mantenimiento",
        "Planear el escaparate de primavera con Sofia",
    ),
    teams=("Ventas", "Proyectos"),
    tags=("VIP", "Hoteles y restaurantes", "Tiendas", "Volver a llamar"),
    industries=("Industria", "Diseño", "Hoteles y restaurantes", "Tiendas"),
    sources=("Web", "Recomendación", "Feria"),
    notes=(
        "80 lámparas y 40 paneles de vidrio. Bahnhofstrasse 21, entrega por el patio.",
        "Prefiere una llamada antes de las 10. Decide junto con Jonas.",
        "La conocimos en la feria. Quiere una primera propuesta antes de fin de mes.",
    ),
    call="Llamada de 12 minutos: entrega confirmada",
    meeting="Visita hecha, medidas tomadas",
    email_sent="Enviados el catálogo y la lista de precios",
    email_received="Pidió dos muestras más",
    notifications=(
        ("Davide te ha asignado una tarea", ""),
        ("Amélie te ha asignado una conversación", "Tomás Silva"),
        ("El negocio ha pasado a negociación", ""),
        ("Davide ha ganado un negocio", ""),
        ("Un presupuesto ha pasado su fecha", ""),
    ),
    forms=("Página de contacto", "Visita al showroom", "Feria"),
    automations=(
        ("Lead nuevo: llamar en un día", "Llamar al lead nuevo"),
        ("Negocio ganado: avisar al responsable", "Negocio ganado, planifica la instalación"),
        ("Lead parado: retomar el contacto", "Escribir de nuevo al lead"),
    ),
    task_created="Tarea creada",
    notification_sent="Notificación enviada",
    supply_template=(
        "Suministro e instalación",
        "1. Objeto\n{{ contract.title }}.\n\n"
        "2. Precio\n{{ contract.value }}, IVA no incluido. La mitad a la firma, la mitad tras "
        "la instalación.\n\n"
        "3. Duración\nDel {{ contract.effective_date }} al {{ contract.end_date }}.\n\n"
        "4. Garantía\nDos años en productos e instalación.",
    ),
    care_template=(
        "Mantenimiento anual",
        "1. Objeto\n{{ contract.title }}: dos visitas al año, piezas incluidas.\n\n"
        "2. Precio\n{{ contract.value }} al año, IVA no incluido.\n\n"
        "3. Duración\nDel {{ contract.effective_date }} al {{ contract.end_date }}, con "
        "renovación anual salvo aviso escrito 30 días antes.",
    ),
    segments=("Familia Rossi", "Contactos de Helvetia Glass"),
    import_file="clientes.csv",
    chats=(
        (
            "¡Hola, Mara! La obra termina el jueves.",
            "¡Qué buena noticia! Reservo al equipo de instalación para el viernes.",
            "Perfecto. ¿Pueden empezar a las 8?",
            "Y mándame el contrato, por favor. Quiero firmarlo esta semana.",
        ),
        (
            "Hola, vi vuestras lámparas en la web. ¿Entregáis en Bolonia?",
            "¡Hola, Marta! Sí, tarda unos diez días.",
            "Qué bien. ¿Cuánto cuestan 12 lámparas?",
        ),
        (
            "El escaparate ha quedado precioso, ¡todos se paran a mirar!",
            "Qué alegría, Sofia. ¿Pensamos en el de primavera?",
            "Sí, llámame la semana que viene.",
            "Hecho, ya está en la agenda.",
        ),
        (
            "Todavía estamos eligiendo entre las dos copas.",
            "Sin prisa. Os mantengo el precio hasta fin de mes.",
        ),
        ("Buenos días, ¿también ilumináis restaurantes pequeños?",),
    ),
    replies=(
        "¡Perfecto, gracias!",
        "Me parece bien. Lo hablo con mi equipo y te digo.",
        "Genial, hablamos pronto 👋",
    ),
    whatsapp_templates=(
        (
            "recordatorio_visita",
            "UTILITY",
            "Hola, {{1}}. Nos vemos el {{2}}. Responde aquí para cambiarlo.",
        ),
        (
            "presupuesto_listo",
            "UTILITY",
            "Hola, {{1}}. Tu presupuesto está listo. ¿Lo comentamos?",
        ),
    ),
    about="Luz y vidrio para tiendas, hoteles y restaurantes.",
)
