from app.demo.texts.base import Texts

TEXTS = Texts(
    flagship="Flagship Zurique",
    window_campaign="Campanha de vitrine",
    menu_glassware="Taças do cardápio",
    lobby_lights="Luzes do lobby",
    showroom_milan="Showroom Milão",
    retainer="Contrato anual 2027",
    summer_terrace="Terraço de verão",
    atelier_paris="Ateliê Paris",
    lost_deal="Reforma do escritório",
    pendant_lamp="Luminária pendente",
    glass_panel="Painel de vidro",
    installation_day="Dia de instalação",
    maintenance="Manutenção das luzes",
    spring_window="Vitrine de primavera",
    tasks=(
        "Ligar para Elena sobre a entrega da flagship",
        "Enviar o orçamento revisado à Porto & Co",
        "Preparar a visita técnica em Zurique",
        "Pedir à Sofia o horário de abertura da loja",
        "Agendar o envio das amostras",
        "Agradecer ao Jonas pela indicação",
        "Medir o teto do lobby",
        "Confirmar a equipe de instalação",
        "Encomendar os painéis de vidro",
        "Retomar o contato com o Lumen Studio",
        "Revisar o contrato de manutenção",
        "Planejar a vitrine de primavera com a Sofia",
    ),
    teams=("Vendas", "Projetos"),
    tags=("VIP", "Hotéis e restaurantes", "Lojas", "Ligar de volta"),
    industries=("Indústria", "Design", "Hotéis e restaurantes", "Varejo"),
    sources=("Site", "Indicação", "Feira"),
    notes=(
        "80 luminárias e 40 painéis de vidro. Bahnhofstrasse 21, entrega pelo pátio.",
        "Prefere ligação antes das 10h. Decide junto com o Jonas.",
        "Conhecemos na feira. Quer uma primeira proposta até o fim do mês.",
    ),
    call="Ligação de 12 minutos: entrega confirmada",
    meeting="Visita feita, medidas tiradas",
    email_sent="Enviamos o catálogo e a tabela de preços",
    email_received="Pediu mais duas amostras",
    notifications=(
        ("Davide atribuiu uma tarefa a você", ""),
        ("Amélie passou uma conversa para você", "Tomás Silva"),
        ("O negócio passou para negociação", ""),
        ("Davide ganhou um negócio", ""),
        ("Um orçamento passou da validade", ""),
    ),
    forms=("Página de contato", "Visita ao showroom", "Feira"),
    automations=(
        ("Lead novo: ligar em até um dia", "Ligar para o lead novo"),
        ("Negócio ganho: avisar o responsável", "Negócio ganho, planeje a instalação"),
        ("Lead parado: retomar contato", "Escrever de novo para o lead"),
    ),
    task_created="Tarefa criada",
    notification_sent="Notificação enviada",
    supply_template=(
        "Fornecimento e instalação",
        "1. Objeto\n{{ contract.title }}.\n\n"
        "2. Preço\n{{ contract.value }}, sem impostos. Metade na assinatura, metade após a "
        "instalação.\n\n"
        "3. Prazo\nDe {{ contract.effective_date }} a {{ contract.end_date }}.\n\n"
        "4. Garantia\nDois anos para produtos e instalação.",
    ),
    care_template=(
        "Manutenção anual",
        "1. Objeto\n{{ contract.title }}: duas visitas por ano, peças incluídas.\n\n"
        "2. Preço\n{{ contract.value }} por ano, sem impostos.\n\n"
        "3. Prazo\nDe {{ contract.effective_date }} a {{ contract.end_date }}, com renovação "
        "anual, salvo aviso por escrito 30 dias antes.",
    ),
    segments=("Família Rossi", "Contatos da Helvetia Glass"),
    import_file="clientes.csv",
    chats=(
        (
            "Oi, Mara! A obra termina na quinta.",
            "Que ótimo! Vou reservar a equipe de instalação para sexta.",
            "Perfeito. Eles podem começar às 8h?",
            "E me manda o contrato, por favor? Quero assinar ainda esta semana.",
        ),
        (
            "Olá, vi as luminárias de vocês no site. Entregam em Bolonha?",
            "Olá, Marta! Sim, leva uns dez dias.",
            "Que bom. Quanto ficam 12 luminárias?",
        ),
        (
            "A vitrine ficou linda, todo mundo para pra olhar!",
            "Que alegria, Sofia. Vamos planejar a de primavera?",
            "Vamos, me liga na semana que vem.",
            "Feito, já está na agenda.",
        ),
        (
            "Ainda estamos escolhendo entre as duas taças.",
            "Sem pressa. Seguro o preço até o fim do mês.",
        ),
        ("Bom dia, vocês também iluminam restaurantes pequenos?",),
    ),
    replies=(
        "Perfeito, obrigada!",
        "Combinado. Vou falar com a equipe e te aviso.",
        "Ótimo, até logo 👋",
    ),
    whatsapp_templates=(
        (
            "lembrete_visita",
            "UTILITY",
            "Olá, {{1}}! Nos vemos em {{2}}. Responda aqui para mudar.",
        ),
        ("orcamento_pronto", "UTILITY", "Olá, {{1}}! Seu orçamento está pronto. Vamos conversar?"),
    ),
    about="Luz e vidro para lojas, hotéis e restaurantes.",
)
