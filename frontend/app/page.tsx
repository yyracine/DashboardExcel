/** Page d'accueil — tâche T0.5 : elle appelle le point de contrôle du serveur.
 *
 * L'appel se fait côté serveur : le navigateur ne connaît pas l'adresse de
 * l'API, et la page ne calcule rien elle-même. Si le serveur ne répond pas,
 * la page le dit au lieu d'afficher un état supposé bon.
 */

import Link from "next/link";

const API_URL = process.env.DASHBOARD_API_URL ?? "http://127.0.0.1:8000";

// Sans cela, Next.js interrogerait le serveur à la construction et servirait
// ensuite une réponse figée.
export const dynamic = "force-dynamic";

type Etat =
  | { joignable: true; statut: string; service: string; version: string }
  | { joignable: false; raison: string };

/** Traduit l'échec technique en une phrase lisible, sans rien supposer. */
function raisonLisible(erreur: unknown): string {
  if (erreur instanceof Error) {
    if (erreur.name === "TimeoutError") {
      return "aucune réponse en 4 secondes";
    }
    const cause = (erreur as { cause?: { code?: string } }).cause;
    if (cause?.code === "ECONNREFUSED") {
      return "rien n'écoute sur cette adresse";
    }
    return erreur.message;
  }
  return String(erreur);
}

async function interroger(): Promise<Etat> {
  try {
    const reponse = await fetch(`${API_URL}/health`, {
      cache: "no-store",
      headers: { accept: "application/json" },
      signal: AbortSignal.timeout(4000),
    });

    if (!reponse.ok) {
      return { joignable: false, raison: `le serveur a répondu ${reponse.status}` };
    }

    const corps: unknown = await reponse.json();
    const champs = (corps ?? {}) as Record<string, unknown>;
    return {
      joignable: true,
      statut: typeof champs.statut === "string" ? champs.statut : "inconnu",
      service: typeof champs.service === "string" ? champs.service : "inconnu",
      version: typeof champs.version === "string" ? champs.version : "inconnue",
    };
  } catch (erreur) {
    return { joignable: false, raison: raisonLisible(erreur) };
  }
}

export default async function Page() {
  const etat = await interroger();
  const sain = etat.joignable && etat.statut === "ok";

  return (
    <main>
      <p className="etape">Phase 0 — socle technique</p>
      <h1>Dashboard Excel</h1>

      <section className="carte">
        <p>
          Cette page confirme que l&apos;interface et le serveur de calcul
          communiquent. Elle n&apos;affiche aucune donnée : les visuels viendront
          uniquement des fichiers que vous importerez.
        </p>
        <p>
          <Link href="/zone">Choisir une feuille et corriger la zone</Link> —
          écran E2, sur un classeur du dossier surveillé.
        </p>
      </section>

      <section className={`carte ${sain ? "carte-ok" : "carte-alerte"}`}>
        <h2>Serveur de calcul</h2>

        {etat.joignable ? (
          <dl>
            <dt>État</dt>
            <dd>{etat.statut}</dd>
            <dt>Service</dt>
            <dd>{etat.service}</dd>
            <dt>Version</dt>
            <dd>{etat.version}</dd>
          </dl>
        ) : (
          <p className="raison">
            Le serveur n&apos;a pas répondu : {etat.raison}.
          </p>
        )}

        <p className="adresse">
          Adresse interrogée : <code>{API_URL}/health</code>
        </p>

        {!sain && (
          <p className="raison">
            Démarrez-le dans un terminal, à la racine du projet :
            <br />
            <code>
              cd backend &amp;&amp; ../.venv/Scripts/python -m uvicorn app.main:app
              --host 127.0.0.1 --port 8000
            </code>
            <br />
            puis rechargez cette page.
          </p>
        )}
      </section>
    </main>
  );
}
