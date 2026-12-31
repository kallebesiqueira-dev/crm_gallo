/**
 * What a failed request says to the person in front of the screen, in the
 * language of the page. The API client has no access to the messages.
 */
type Kind = "demo" | "missing" | "role" | "conflict" | "stale" | "size" | "fields" | "signin" | "password" | "wait" | "credits" | "other";

const TEXT: Record<string, Record<Kind, string>> = {
  en: {
    demo: "This stays switched off in the demo. Create an account to use it.",
    missing: "This record no longer exists.",
    role: "Your role does not allow this.",
    conflict: "This already exists or was already done.",
    stale: "Someone changed this in the meantime. Reload and try again.",
    size: "This file is too large.",
    fields: "Please check the fields and try again.",
    signin: "Wrong email or password.",
    password: "The current password is wrong.",
    wait: "Too many requests at once. Try again in a moment.",
    credits: "The AI credits of your plan are used up for this month.",
    other: "That did not work. Please try again in a moment.",
  },
  de: {
    demo: "Das bleibt in der Demo ausgeschaltet. Erstellen Sie ein Konto, um es zu nutzen.",
    missing: "Diesen Eintrag gibt es nicht mehr.",
    role: "Ihre Rolle erlaubt das nicht.",
    conflict: "Das gibt es bereits oder wurde schon erledigt.",
    stale: "Der Eintrag wurde inzwischen geändert. Laden Sie neu und versuchen Sie es noch einmal.",
    size: "Diese Datei ist zu gross.",
    fields: "Bitte prüfen Sie die Felder und versuchen Sie es noch einmal.",
    signin: "E-Mail oder Passwort stimmt nicht.",
    password: "Das aktuelle Passwort stimmt nicht.",
    wait: "Zu viele Anfragen auf einmal. Versuchen Sie es gleich noch einmal.",
    credits: "Die KI-Credits Ihres Plans sind für diesen Monat aufgebraucht.",
    other: "Das hat nicht geklappt. Versuchen Sie es gleich noch einmal.",
  },
  fr: {
    demo: "Cela reste désactivé dans la démo. Créez un compte pour l’utiliser.",
    missing: "Cet élément n’existe plus.",
    role: "Votre rôle ne le permet pas.",
    conflict: "Cela existe déjà ou a déjà été fait.",
    stale: "Quelqu’un l’a modifié entre-temps. Rechargez et réessayez.",
    size: "Ce fichier est trop volumineux.",
    fields: "Vérifiez les champs et réessayez.",
    signin: "E-mail ou mot de passe incorrect.",
    password: "Le mot de passe actuel est incorrect.",
    wait: "Trop de demandes à la fois. Réessayez dans un instant.",
    credits: "Les crédits IA de votre offre sont épuisés pour ce mois.",
    other: "Cela n’a pas fonctionné. Réessayez dans un instant.",
  },
  it: {
    demo: "Nella demo resta disattivato. Crea un account per usarlo.",
    missing: "Questo elemento non esiste più.",
    role: "Il tuo ruolo non lo permette.",
    conflict: "Esiste già o è già stato fatto.",
    stale: "Qualcuno l’ha modificato nel frattempo. Ricarica e riprova.",
    size: "Questo file è troppo grande.",
    fields: "Controlla i campi e riprova.",
    signin: "E-mail o password non corretti.",
    password: "La password attuale non è corretta.",
    wait: "Troppe richieste insieme. Riprova tra un attimo.",
    credits: "I crediti IA del tuo piano sono finiti per questo mese.",
    other: "Non ha funzionato. Riprova tra un attimo.",
  },
  rm: {
    demo: "Quai resta deactivà en la demo. Crea in conto per l’utilisar.",
    missing: "Quest element n’exista betg pli.",
    role: "Tia rolla na permetta betg quai.",
    conflict: "Quai exista gia u è gia vegnì fatg.",
    stale: "Insatgi ha midà quai entant. Chargia danovamain ed emprova anc ina giada.",
    size: "Questa datoteca è memia gronda.",
    fields: "Controllescha ils champs ed emprova anc ina giada.",
    signin: "E-mail u pled-clav betg correct.",
    password: "Il pled-clav actual n’è betg correct.",
    wait: "Memia bleras dumondas a medem temp. Emprova en in mument.",
    credits: "Ils credits IA da tes plan èn exaurids per quest mais.",
    other: "Quai n’ha betg funcziunà. Emprova en in mument.",
  },
  pt: {
    demo: "Isso fica desligado na demo. Crie uma conta para usar.",
    missing: "Este registro não existe mais.",
    role: "Sua função não permite isso.",
    conflict: "Isso já existe ou já foi feito.",
    stale: "Alguém alterou isto enquanto você editava. Recarregue e tente de novo.",
    size: "Este arquivo é grande demais.",
    fields: "Confira os campos e tente de novo.",
    signin: "E-mail ou senha incorretos.",
    password: "A senha atual não confere.",
    wait: "Muitos pedidos ao mesmo tempo. Tente de novo em instantes.",
    credits: "Os créditos de IA do seu plano acabaram neste mês.",
    other: "Não deu certo. Tente de novo em instantes.",
  },
  es: {
    demo: "Esto queda desactivado en la demo. Crea una cuenta para usarlo.",
    missing: "Este registro ya no existe.",
    role: "Tu rol no lo permite.",
    conflict: "Esto ya existe o ya se hizo.",
    stale: "Alguien lo cambió mientras tanto. Recarga e inténtalo de nuevo.",
    size: "Este archivo es demasiado grande.",
    fields: "Revisa los campos e inténtalo de nuevo.",
    signin: "Correo o contraseña incorrectos.",
    password: "La contraseña actual no es correcta.",
    wait: "Demasiadas solicitudes a la vez. Inténtalo en un momento.",
    credits: "Los créditos de IA de tu plan se agotaron este mes.",
    other: "No ha funcionado. Inténtalo de nuevo en un momento.",
  },
};

const BY_STATUS: Record<number, Kind> = {
  400: "fields",
  401: "signin",
  403: "role",
  404: "missing",
  409: "conflict",
  412: "stale",
  413: "size",
  422: "fields",
  429: "wait",
};

function pageLanguage(): string {
  return typeof document === "undefined" ? "" : document.documentElement.lang;
}

/** `detail` is what the server said; it stays as is only for English readers. */
export function errorText(status: number, detail: unknown): string {
  const lang = pageLanguage();
  const text = TEXT[lang] ?? TEXT.en;
  if (detail === "demo_not_available") return text.demo;
  if (typeof detail === "string" && detail.startsWith("Monthly AI credits")) return text.credits;
  if (detail === "Current password is incorrect" || detail === "Password incorrect") return text.password;
  const readable = typeof detail === "string" && detail && status < 500;
  if (readable && (lang === "en" || !TEXT[lang])) return detail;
  return text[BY_STATUS[status] ?? "other"];
}

const DEMO_NOTES = new Set(Object.values(TEXT).map((t) => t.demo));

/** True for the note about what the demo keeps closed: nothing went wrong. */
export function isDemoNote(message: unknown): boolean {
  return typeof message === "string" && DEMO_NOTES.has(message);
}
