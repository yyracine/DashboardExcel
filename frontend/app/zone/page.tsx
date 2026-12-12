"use client";

/** Écran E2 — choix de la feuille et correction de la zone (tâche T1.6).
 *
 * L'écran n'analyse rien lui-même : il demande au serveur local, affiche ce
 * qu'il reçoit, et envoie la correction au serveur. Les cinq nombres sont
 * vérifiés côté serveur : un refus arrive ici avec sa phrase en français.
 *
 * Aucun chiffre n'est calculé ici : la zone, les lignes retenues et les alertes
 * viennent du serveur, tels quels.
 */

import Link from "next/link";
import { useEffect, useState } from "react";

const API_URL =
  process.env.NEXT_PUBLIC_DASHBOARD_API_URL ?? "http://127.0.0.1:8000";

type Classeur = { nom: string; taille_octets: number };
type FeuilleListee = {
  nom: string;
  etat: string;
  lignes: number;
  colonnes: number;
  zone: string;
};

type Zone = {
  min_ligne: number;
  max_ligne: number;
  min_colonne: number;
  max_colonne: number;
};

type EtatFeuille = {
  fichier: string;
  feuille: string;
  origine: "détection" | "vous";
  zone_utilisee: Zone | null;
  reference_utilisee: string;
  entete: { ligne: number; score: number | null; confiance: string } | null;
  donnees: {
    premiere_ligne: number | null;
    derniere_ligne: number | null;
    nb_retenues: number;
    lignes_vides: number[];
    lignes_de_total: { ligne: number; libelle: string }[];
    lignes_formule: number[];
  };
  colonnes: { vides: string[]; sans_intitule: string[] };
  alertes: string[];
  apercu: {
    premiere_ligne: number | null;
    colonnes: string[];
    lignes: { numero: number; cellules: string[] }[];
  };
};

type Champs = {
  entete_ligne: string;
  premiere_ligne: string;
  derniere_ligne: string;
  premiere_colonne: string;
  derniere_colonne: string;
};

const CHAMPS_VIDES: Champs = {
  entete_ligne: "",
  premiere_ligne: "",
  derniere_ligne: "",
  premiere_colonne: "",
  derniere_colonne: "",
};

/** Appel au serveur local ; un refus remonte sa phrase telle quelle. */
async function appeler<T>(chemin: string, init?: RequestInit): Promise<T> {
  const reponse = await fetch(`${API_URL}${chemin}`, {
    cache: "no-store",
    ...init,
  });
  const corps: unknown = await reponse.json().catch(() => null);
  if (!reponse.ok) {
    const message = (corps as { message?: string } | null)?.message;
    throw new Error(message ?? `le serveur a répondu ${reponse.status}`);
  }
  return corps as T;
}

function messageDe(probleme: unknown): string {
  return probleme instanceof Error ? probleme.message : String(probleme);
}

/* Lien vers E3 : la feuille choisie, et la zone corrigée si elle est la vôtre. */
function lienColonnes(fichier: string, feuille: string, etat: EtatFeuille): string {
  const parametres = new URLSearchParams({ fichier, feuille });
  const zone = etat.zone_utilisee;
  const premiere = etat.donnees.premiere_ligne;
  if (etat.origine === "vous" && zone && etat.entete && premiere) {
    parametres.set("entete_ligne", String(etat.entete.ligne));
    parametres.set("premiere_ligne", String(premiere));
    parametres.set(
      "derniere_ligne",
      String(etat.donnees.derniere_ligne ?? zone.max_ligne),
    );
    parametres.set("premiere_colonne", String(zone.min_colonne));
    parametres.set("derniere_colonne", String(zone.max_colonne));
  }
  return `/colonnes?${parametres.toString()}`;
}

function champsDepuis(etat: EtatFeuille): Champs {
  const zone = etat.zone_utilisee;
  const entete = etat.entete?.ligne;
  const premiere = etat.donnees.premiere_ligne;
  if (!zone || !entete || !premiere) {
    return CHAMPS_VIDES;
  }
  return {
    entete_ligne: String(entete),
    premiere_ligne: String(premiere),
    derniere_ligne: String(etat.donnees.derniere_ligne ?? zone.max_ligne),
    premiere_colonne: String(zone.min_colonne),
    derniere_colonne: String(zone.max_colonne),
  };
}

export default function PageZone() {
  const [classeurs, setClasseurs] = useState<Classeur[]>([]);
  const [alertesFichiers, setAlertesFichiers] = useState<string[]>([]);
  const [fichier, setFichier] = useState("");
  const [feuilles, setFeuilles] = useState<FeuilleListee[]>([]);
  const [feuille, setFeuille] = useState("");
  const [etat, setEtat] = useState<EtatFeuille | null>(null);
  const [champs, setChamps] = useState<Champs>(CHAMPS_VIDES);
  const [erreur, setErreur] = useState("");
  const [chargement, setChargement] = useState("");

  useEffect(() => {
    setChargement("lecture du dossier surveillé");
    appeler<{ classeurs: Classeur[]; alertes: string[] }>("/fichiers")
      .then((reponse) => {
        setClasseurs(reponse.classeurs);
        setAlertesFichiers(reponse.alertes);
      })
      .catch((probleme: unknown) => setErreur(messageDe(probleme)))
      .finally(() => setChargement(""));
  }, []);

  async function choisirFichier(nom: string) {
    setFichier(nom);
    setFeuille("");
    setFeuilles([]);
    setEtat(null);
    setErreur("");
    if (!nom) {
      return;
    }
    setChargement("lecture des feuilles");
    try {
      const reponse = await appeler<{ feuilles: FeuilleListee[] }>(
        `/feuilles?fichier=${encodeURIComponent(nom)}`,
      );
      setFeuilles(reponse.feuilles);
    } catch (probleme) {
      setErreur(messageDe(probleme));
    } finally {
      setChargement("");
    }
  }

  async function choisirFeuille(nom: string) {
    setFeuille(nom);
    setEtat(null);
    setErreur("");
    if (!nom || !fichier) {
      return;
    }
    setChargement("analyse de la feuille");
    try {
      const reponse = await appeler<EtatFeuille>(
        `/feuille?fichier=${encodeURIComponent(fichier)}&feuille=${encodeURIComponent(nom)}`,
      );
      setEtat(reponse);
      setChamps(champsDepuis(reponse));
    } catch (probleme) {
      setErreur(messageDe(probleme));
    } finally {
      setChargement("");
    }
  }

  async function corriger(evenement: React.FormEvent) {
    evenement.preventDefault();
    if (!fichier || !feuille) {
      return;
    }
    // Un champ vide partirait en 0 et le serveur répondrait sur une ligne 0 :
    // mieux vaut le dire tout de suite.
    if (Object.values(champs).some((valeur) => valeur.trim() === "")) {
      setErreur("chaque champ de la zone doit être rempli");
      return;
    }
    setErreur("");
    setChargement("vérification de la zone");
    try {
      const reponse = await appeler<EtatFeuille>("/zone", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          fichier,
          feuille,
          entete_ligne: Number(champs.entete_ligne),
          premiere_ligne: Number(champs.premiere_ligne),
          derniere_ligne: Number(champs.derniere_ligne),
          premiere_colonne: Number(champs.premiere_colonne),
          derniere_colonne: Number(champs.derniere_colonne),
        }),
      });
      setEtat(reponse);
      setChamps(champsDepuis(reponse));
    } catch (probleme) {
      setErreur(messageDe(probleme));
    } finally {
      setChargement("");
    }
  }

  const zone = etat?.zone_utilisee ?? null;
  // La colonne d'une cellule d'aperçu se déduit de la première colonne de la
  // zone : l'aperçu commence toujours là.
  const dansZone = (numero: number, index: number) =>
    zone !== null &&
    numero >= zone.min_ligne &&
    numero <= zone.max_ligne &&
    zone.min_colonne + index <= zone.max_colonne;

  return (
    <main>
      <p className="etape">Phase 1 — écran E2</p>
      <h1>Feuille et zone</h1>

      <section className="carte">
        <p>
          Choisissez un classeur du dossier surveillé, puis sa feuille.
          L&apos;application propose une zone ; vous pouvez la corriger si elle
          se trompe. Elle n&apos;invente aucune valeur : ce que vous voyez vient
          du fichier.
        </p>
      </section>

      {erreur && (
        <section className="carte carte-alerte">
          <h2>Ce n&apos;est pas passé</h2>
          <p className="raison">{erreur}</p>
        </section>
      )}

      <section className="carte">
        <h2>Classeur</h2>
        <select
          value={fichier}
          onChange={(evenement) => void choisirFichier(evenement.target.value)}
        >
          <option value="">— choisir un classeur —</option>
          {classeurs.map((classeur) => (
            <option key={classeur.nom} value={classeur.nom}>
              {classeur.nom} ({Math.round(classeur.taille_octets / 1024)} Ko)
            </option>
          ))}
        </select>
        {alertesFichiers.map((alerte) => (
          <p className="raison" key={alerte}>
            {alerte}
          </p>
        ))}

        {feuilles.length > 0 && (
          <>
            <h2>Feuille</h2>
            <select
              value={feuille}
              onChange={(evenement) => void choisirFeuille(evenement.target.value)}
            >
              <option value="">— choisir une feuille —</option>
              {feuilles.map((liste) => (
                <option key={liste.nom} value={liste.nom}>
                  {liste.nom} — {liste.lignes} ligne(s), {liste.colonnes} colonne(s)
                  {liste.etat === "masquée" ? " (masquée)" : ""}
                </option>
              ))}
            </select>
          </>
        )}
        {chargement && <p className="adresse">{chargement}…</p>}
      </section>

      {etat && (
        <>
          <section
            className={`carte ${
              etat.origine === "vous"
                ? "carte-ok"
                : etat.entete?.confiance === "fiable"
                  ? "carte-ok"
                  : "carte-alerte"
            }`}
          >
            <h2>Zone</h2>
            <dl>
              <dt>Zone utilisée</dt>
              <dd>{etat.reference_utilisee}</dd>
              <dt>Origine</dt>
              <dd>
                {etat.origine === "vous"
                  ? "zone définie par vous"
                  : `détection (${etat.entete?.confiance ?? "sans en-tête"})`}
              </dd>
              <dt>En-tête</dt>
              <dd>
                {etat.entete
                  ? `ligne ${etat.entete.ligne}`
                  : "aucun reconnu"}
                {typeof etat.entete?.score === "number"
                  ? ` — score ${etat.entete.score.toFixed(2)}`
                  : ""}
              </dd>
              <dt>Lignes retenues</dt>
              <dd>{etat.donnees.nb_retenues}</dd>
            </dl>
            {etat.origine === "détection" &&
              etat.entete?.confiance !== "fiable" && (
                <p className="raison">
                  Zone à vérifier : la détection n&apos;est pas sûre. Corrigez la
                  ligne d&apos;en-tête et la plage ci-dessous.
                </p>
              )}
            {etat.origine === "vous" && (
              <p className="adresse">
                Aucun score : cette zone est la vôtre, elle n&apos;a pas été
                détectée.
              </p>
            )}
          </section>

          <section className="carte">
            <h2>Haut du tableau</h2>
            <div className="apercu">
              <table>
                <thead>
                  <tr>
                    <th />
                    {etat.apercu.colonnes.map((lettre) => (
                      <th key={lettre}>{lettre}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {etat.apercu.lignes.map((ligne) => (
                    <tr
                      key={ligne.numero}
                      className={
                        etat.entete?.ligne === ligne.numero ? "ligne-entete" : ""
                      }
                    >
                      <th>{ligne.numero}</th>
                      {ligne.cellules.map((cellule, index) => (
                        <td
                          key={index}
                          className={dansZone(ligne.numero, index) ? "zone" : ""}
                        >
                          {cellule}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="carte">
            <h2>Corriger la zone</h2>
            <form onSubmit={(evenement) => void corriger(evenement)}>
              <div className="champs">
                <label>
                  Ligne d&apos;en-tête
                  <input
                    type="number"
                    value={champs.entete_ligne}
                    onChange={(e) =>
                      setChamps({ ...champs, entete_ligne: e.target.value })
                    }
                  />
                </label>
                <label>
                  Première ligne de données
                  <input
                    type="number"
                    value={champs.premiere_ligne}
                    onChange={(e) =>
                      setChamps({ ...champs, premiere_ligne: e.target.value })
                    }
                  />
                </label>
                <label>
                  Dernière ligne
                  <input
                    type="number"
                    value={champs.derniere_ligne}
                    onChange={(e) =>
                      setChamps({ ...champs, derniere_ligne: e.target.value })
                    }
                  />
                </label>
                <label>
                  Première colonne
                  <input
                    type="number"
                    value={champs.premiere_colonne}
                    onChange={(e) =>
                      setChamps({ ...champs, premiere_colonne: e.target.value })
                    }
                  />
                </label>
                <label>
                  Dernière colonne
                  <input
                    type="number"
                    value={champs.derniere_colonne}
                    onChange={(e) =>
                      setChamps({ ...champs, derniere_colonne: e.target.value })
                    }
                  />
                </label>
              </div>
              <button type="submit">Appliquer la zone</button>
            </form>
          </section>

          <section className="carte">
            <h2>Alertes</h2>
            {etat.alertes.length === 0 ? (
              <p>Aucune alerte sur cette feuille.</p>
            ) : (
              <ul>
                {etat.alertes.map((alerte) => (
                  <li key={alerte}>{alerte}</li>
                ))}
              </ul>
            )}
            <p>
              <Link href={lienColonnes(fichier, feuille, etat)}>
                Valider les colonnes — écran E3
              </Link>
            </p>
          </section>
        </>
      )}
    </main>
  );
}
