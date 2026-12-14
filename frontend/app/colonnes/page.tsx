"use client";

/** Écran E3 — validation des colonnes (tâche T1.8).
 *
 * L'écran n'analyse rien lui-même : il demande au serveur local les colonnes
 * proposées, affiche ce qu'il reçoit, et renvoie ses choix. Le type, le rôle,
 * la confiance et les alertes viennent du serveur ; chaque valeur fautive est
 * affichée telle quelle avec sa raison.
 *
 * La question des dates (tâche T1.7) se pose ici, une colonne à la fois : la
 * réponse est appliquée par `POST /dates`, et elle n'est pas encore gardée
 * dans le contrat.
 *
 * Valider enregistre le contrat (tâche T1.11) : le serveur lui donne un numéro
 * de version, et l'écran affiche ce numéro avec l'historique du dataset. Un
 * contrat identique au dernier ne crée pas de version de plus.
 *
 * Changer un type (tâche T1.9) demande au serveur le profil recalculé de cette
 * colonne : les valeurs qui ne passent pas le type choisi arrivent avec leur
 * raison, et remplacent le profil du fichier pour cette colonne.
 *
 * Les règles bloquantes (tâche T1.10) viennent du serveur avec chaque colonne :
 * un conflit est listé avec la correction attendue, et le bouton de validation
 * reste désactivé tant qu'il en existe un.
 *
 * Les lignes écartées (tâche T1.12) : la détection propose, vous ajoutez vos
 * lignes et vous pouvez retirer les vôtres. Le serveur reprofile tout sans
 * elles, et le contrat garde leurs numéros.
 */

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

const API_URL =
  process.env.NEXT_PUBLIC_DASHBOARD_API_URL ?? "http://127.0.0.1:8000";

const TYPES = ["entier", "décimal", "date", "texte", "booléen", "mixte"];
const ROLES = ["date", "dimension", "mesure", "ignorée"];
// Raison que le serveur écrit sur une ligne que vous écartez : c'est elle qui
// distingue vos lignes de celles de la détection (`validation.RAISON_VOUS`).
const RAISON_VOUS = "exclue par vous";
const CHAMPS_ZONE = [
  "entete_ligne",
  "premiere_ligne",
  "derniere_ligne",
  "premiere_colonne",
  "derniere_colonne",
] as const;

type Valeur = { ligne: number; valeur: string; raison: string | null };
type Exemple = {
  ligne: number;
  valeur: string;
  "jj/mm"?: string | null;
  "mm/jj"?: string | null;
  date?: string;
};
type Question = {
  type: string;
  question: string;
  nb: number;
  exemples: Exemple[];
};
type Dates = {
  dates_reelles: number;
  dates_texte: number;
  ambigues: number;
  series: number;
  non_lues: number;
  questions: Question[];
};
type Colonne = {
  lettre: string;
  intitule: string;
  nom: string;
  type: string;
  role: string;
  confiance: string;
  completude: number | null;
  remplies: number;
  nb_lignes: number;
  fautives_total: number;
  bloquants: string[];
  alertes: string[];
  dates: Dates | null;
  valeurs: Valeur[];
  valeurs_totales: number;
};
type Table = {
  fichier: string;
  feuille: string;
  zone: string;
  origine: "détection" | "vous";
  entete_ligne: number | null;
  premiere_ligne: number;
  derniere_ligne: number;
  nb_lignes: number;
  colonnes: Colonne[];
  lignes_exclues: { ligne: number; raison: string }[];
};
type Choix = { intitule: string; type: string; role: string };
type ReponseDates = { jour_mois?: string; series?: boolean };
type Enregistrement = { version: number; nouvelle: boolean; fichier: string };
type Validation = {
  valide: boolean;
  contrat: Record<string, unknown> | null;
  problemes: string[];
  colonnes_vides?: string[];
  enregistrement?: Enregistrement;
  versions?: Version[];
};
type Version = {
  version: number;
  cree_le: string | null;
  colonnes: number | null;
  lignes_exclues: number | null;
  probleme: string | null;
};
type Application = {
  colonne: string;
  nb_converties: number;
  conversions: { ligne: number; avant: string; apres: string; regle: string }[];
  restantes: { ligne: number; valeur: string; raison: string }[];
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

function texteReponse(reponse: ReponseDates): string {
  const morceaux: string[] = [];
  if (reponse.jour_mois) {
    morceaux.push(
      reponse.jour_mois === "jj/mm"
        ? "jour puis mois (jj/mm)"
        : "mois puis jour (mm/jj)",
    );
  }
  if (reponse.series !== undefined) {
    morceaux.push(
      reponse.series ? "nombres lus comme dates Excel" : "nombres laissés tels quels",
    );
  }
  return morceaux.join(" ; ");
}

function classeConfiance(confiance: string): string {
  if (confiance === "fiable") {
    return "badge badge-ok";
  }
  return confiance === "ambigu" ? "badge badge-ambigu" : "badge badge-verif";
}

function Contenu() {
  const parametres = useSearchParams();
  const requete = parametres.toString();
  const fichier = parametres.get("fichier") ?? "";
  const feuille = parametres.get("feuille") ?? "";

  const [table, setTable] = useState<Table | null>(null);
  const [choix, setChoix] = useState<Record<string, Choix>>({});
  const [profils, setProfils] = useState<Record<string, Colonne>>({});
  const [selection, setSelection] = useState("");
  const [erreur, setErreur] = useState("");
  const [chargement, setChargement] = useState("");
  const [validation, setValidation] = useState<Validation | null>(null);
  const [application, setApplication] = useState<Application | null>(null);
  const [reponses, setReponses] = useState<Record<string, ReponseDates>>({});
  const [noteDates, setNoteDates] = useState("");
  const [exclues, setExclues] = useState<number[]>([]);
  const [saisieLigne, setSaisieLigne] = useState("");

  useEffect(() => {
    if (!fichier || !feuille) {
      setErreur("aucun classeur ou aucune feuille : revenez à l'écran E2");
      return;
    }
    setChargement("lecture des colonnes");
    appeler<Table>(`/colonnes?${requete}`)
      .then((reponse) => {
        setTable(reponse);
        setChoix(
          Object.fromEntries(
            reponse.colonnes.map((colonne) => [
              colonne.lettre,
              {
                intitule: colonne.intitule || colonne.nom,
                type: colonne.type,
                role: colonne.role,
              },
            ]),
          ),
        );
        setSelection(reponse.colonnes[0]?.lettre ?? "");
        setProfils({});
        setValidation(null);
        setApplication(null);
        setReponses({});
        setNoteDates("");
        setExclues([]);
        setSaisieLigne("");
      })
      .catch((probleme: unknown) => setErreur(messageDe(probleme)))
      .finally(() => setChargement(""));
  }, [requete, fichier, feuille]);

  /** Profil recalculé pour le type choisi, ou profil du fichier.
   *
   * Le type est comparé au choix courant : une réponse qui arrive après un
   * autre changement est ignorée, jamais affichée à la place du bon profil.
   */
  function profilDe(colonne: Colonne): Colonne {
    const profil = profils[colonne.lettre];
    const courant = choix[colonne.lettre];
    return profil && profil.type === courant?.type && profil.role === courant?.role
      ? profil
      : colonne;
  }

  /** Chaque colonne avec le profil affiché, calculé une fois par rendu. */
  const vues = (table?.colonnes ?? []).map((c) => ({
    base: c,
    profil: profilDe(c),
  }));
  const vue = vues.find((v) => v.base.lettre === selection) ?? null;
  const base = vue?.base ?? null;
  const colonne = vue?.profil ?? null;

  /** Conflits bloquants du choix affiché, colonne par colonne (T1.10). */
  const blocages = vues.flatMap(({ base: c, profil }) =>
    profil.bloquants.map((message) => ({ lettre: c.lettre, message })),
  );

  function modifierChoix(lettre: string, changement: Partial<Choix>) {
    setChoix((actuel) => ({
      ...actuel,
      [lettre]: { ...actuel[lettre], ...changement },
    }));
    setValidation(null);
  }

  /** Adresse des colonnes avec vos exclusions (tâche T1.12). */
  function urlColonnes(excluesSuivantes: number[]): string {
    const parametresUrl = new URLSearchParams(parametres.toString());
    for (const ligne of excluesSuivantes) {
      parametresUrl.append("exclues", String(ligne));
    }
    return `/colonnes?${parametresUrl.toString()}`;
  }

  function zoneDemandee(): Record<string, number> | null {
    const zone: Record<string, number> = {};
    for (const champ of CHAMPS_ZONE) {
      const valeur = parametres.get(champ);
      if (valeur === null) {
        return null;
      }
      zone[champ] = Number(valeur);
    }
    return zone;
  }

  /** Profil recalculé d'une colonne pour un choix, une réponse et des lignes.
   *
   * Une seule demande pour les trois changements de l'écran : le type et le
   * rôle choisis, la réponse aux dates, et les lignes que vous écartez.
   */
  function demanderProfil(
    lettre: string,
    choixColonne: Choix,
    excluesDemandees: number[],
    dates?: ReponseDates,
  ): Promise<Colonne> {
    return appeler<Colonne>("/colonne", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        fichier,
        feuille,
        colonne: lettre,
        type: choixColonne.type,
        role: choixColonne.role,
        zone: zoneDemandee(),
        dates,
        exclues: excluesDemandees,
      }),
    });
  }

  /** Recharge le tableau sans vos lignes, en gardant vos autres choix.
   *
   * Le profil de chaque colonne change quand une ligne quitte le tableau : le
   * serveur les recalcule tous, et les profils recalculés pour un type choisi
   * sont redemandés pour que l'écran ne montre pas un profil périmé. Rend
   * `false` quand le serveur refuse : l'appelant n'a rien à appliquer.
   */
  async function recharger(excluesSuivantes: number[]): Promise<boolean> {
    const suivante = await lancer("relecture du tableau", async () => {
      const table2 = await appeler<Table>(urlColonnes(excluesSuivantes));
      const aRecalculer = table2.colonnes.filter((colonne) => {
        const courant = choix[colonne.lettre];
        return (
          courant &&
          (courant.type !== colonne.type || courant.role !== colonne.role)
        );
      });
      const profils2 = await Promise.all(
        aRecalculer.map((colonne) =>
          demanderProfil(
            colonne.lettre,
            choix[colonne.lettre],
            excluesSuivantes,
          ),
        ),
      );
      return {
        table: table2,
        profils: Object.fromEntries(profils2.map((p) => [p.lettre, p])),
      };
    });
    if (!suivante) {
      return false;
    }
    setTable(suivante.table);
    setExclues(excluesSuivantes);
    setProfils(suivante.profils);
    setValidation(null);
    return true;
  }

  /** Appel au serveur avec son message d'attente ; un refus s'affiche.
   *
   * Rend `null` quand l'appel échoue : l'appelant n'a rien à appliquer.
   */
  async function lancer<T>(
    message: string,
    action: () => Promise<T>,
  ): Promise<T | null> {
    setErreur("");
    setChargement(message);
    try {
      return await action();
    } catch (probleme) {
      setErreur(messageDe(probleme));
      return null;
    } finally {
      setChargement("");
    }
  }

  /** Change un choix et demande le profil recalculé pour ce choix (T1.9, T1.10).
   *
   * Le type et le rôle partent ensemble : les fautes et les conflits affichés
   * décrivent exactement le choix visible à l'écran. Si le serveur refuse, le
   * choix d'avant revient : un choix que le serveur n'a pas calculé ne reste
   * pas affiché avec le profil d'un autre.
   */
  async function recalculer(lettre: string, changement: Partial<Choix>) {
    const avant = choix[lettre];
    modifierChoix(lettre, changement);
    const { type } = { ...avant, ...changement };
    const profil = await lancer(
      `recalcul du profil de la colonne ${lettre}`,
      () => demanderProfil(lettre, { ...avant, ...changement }, exclues),
    );
    if (profil) {
      setProfils((actuel) => ({ ...actuel, [lettre]: profil }));
      // Une réponse aux dates ne tient que sur une colonne de type date :
      // changer de type la retire, et l'écran le dit (décision 44).
      if (type !== "date" && reponses[lettre]) {
        setReponses((actuel) => {
          const suivant = { ...actuel };
          delete suivant[lettre];
          return suivant;
        });
        setNoteDates(
          `La réponse aux dates de la colonne ${lettre} a été retirée : le type n'est plus « date ».`,
        );
      }
      return;
    }
    setChoix((actuel) => ({ ...actuel, [lettre]: avant }));
  }

  async function valider() {
    if (!table) {
      return;
    }
    const reponse = await lancer("vérification du tableau", () =>
      appeler<Validation>("/colonnes", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          fichier,
          feuille,
          colonnes: table.colonnes.map((c) => ({
            lettre: c.lettre,
            ...choix[c.lettre],
          })),
          exclues,
          zone: zoneDemandee(),
          dates: reponses,
        }),
      }),
    );
    if (reponse) {
      setValidation(reponse);
    }
  }

  async function repondre(
    lettre: string,
    reponse: { jour_mois?: string; series?: boolean },
  ) {
    const application = await lancer("application de votre réponse", () =>
      appeler<Application>("/dates", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          fichier,
          feuille,
          colonne: lettre,
          jour_mois: reponse.jour_mois ?? null,
          series: reponse.series ?? null,
        }),
      }),
    );
    if (application) {
      setApplication(application);
      const gardees = { ...reponses, [lettre]: { ...reponses[lettre], ...reponse } };
      setReponses(gardees);
      setNoteDates("");
      // La réponse change la confiance et les alertes de la colonne : le
      // serveur la reprofile tout de suite, et la ligne suit (décision 45).
      const profil = await lancer(`recalcul de la colonne ${lettre}`, () =>
        demanderProfil(lettre, choix[lettre], exclues, gardees[lettre]),
      );
      if (profil) {
        setProfils((actuel) => ({ ...actuel, [lettre]: profil }));
      }
    }
  }

  const avecAlertes = vues.filter(({ profil }) => profil.alertes.length > 0).length;
  const versions = validation?.versions ?? [];

  return (
    <main>
      <p className="etape">Phase 1 — écran E3</p>
      <h1>Validation des colonnes</h1>

      <section className="carte">
        <p>
          Voici ce que l&apos;application a lu dans chaque colonne : intitulé,
          type, rôle, complétude, confiance et alertes. Le type et le rôle sont
          des propositions. Vous pouvez les changer, puis valider le tableau.
          Rien n&apos;est inventé : chaque valeur affichée vient du fichier.
        </p>
        <p>
          <Link href="/zone">Revenir à l&apos;écran E2</Link>
        </p>
      </section>

      {erreur && (
        <section className="carte carte-alerte">
          <h2>Ce n&apos;est pas passé</h2>
          <p className="raison">{erreur}</p>
        </section>
      )}

      {chargement && <p className="adresse">{chargement}…</p>}

      {table && (
        <>
          <section className={`carte ${table.origine === "vous" ? "carte-ok" : ""}`}>
            <h2>Tableau lu</h2>
            <dl>
              <dt>Classeur</dt>
              <dd>{table.fichier}</dd>
              <dt>Feuille</dt>
              <dd>{table.feuille}</dd>
              <dt>Zone</dt>
              <dd>
                {table.zone} —{" "}
                {table.origine === "vous" ? "définie par vous" : "détectée"}
              </dd>
              <dt>En-tête</dt>
              <dd>
                {table.entete_ligne === null
                  ? "aucun reconnu"
                  : `ligne ${table.entete_ligne}`}
              </dd>
              <dt>Lignes de données</dt>
              <dd>
                {table.nb_lignes} (lignes {table.premiere_ligne} à{" "}
                {table.derniere_ligne})
              </dd>
            </dl>
          </section>

          <section className="carte">
            <h2>Colonnes</h2>
            <div className="apercu">
              <table className="tableau-colonnes">
                <thead>
                  <tr>
                    <th>Lettre</th>
                    <th>Intitulé</th>
                    <th>Type</th>
                    <th>Rôle</th>
                    <th>Complétude</th>
                    <th>Confiance</th>
                    <th>Alertes</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {vues.map(({ base: c, profil }) => {
                    return (
                      <tr
                        key={c.lettre}
                        className={`${c.lettre === selection ? "ligne-choisie " : ""}${
                          profil.bloquants.length > 0 ? "ligne-bloquee" : ""
                        }`}
                      >
                        <th>{c.lettre}</th>
                        <td>
                          <input
                            type="text"
                            aria-label={`Intitulé de la colonne ${c.lettre}`}
                            value={choix[c.lettre]?.intitule ?? c.nom}
                            onChange={(e) =>
                              modifierChoix(c.lettre, { intitule: e.target.value })
                            }
                          />
                        </td>
                        <td>
                          <select
                            aria-label={`Type de la colonne ${c.lettre}`}
                            value={choix[c.lettre]?.type ?? c.type}
                            onChange={(e) =>
                              void recalculer(c.lettre, { type: e.target.value })
                            }
                          >
                            {(choix[c.lettre]?.type ?? c.type) === "vide" && (
                              <option value="vide">vide (aucune valeur)</option>
                            )}
                            {TYPES.map((type) => (
                              <option key={type} value={type}>
                                {type}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td>
                          <select
                            aria-label={`Rôle de la colonne ${c.lettre}`}
                            value={choix[c.lettre]?.role ?? c.role}
                            onChange={(e) =>
                              void recalculer(c.lettre, { role: e.target.value })
                            }
                          >
                            {ROLES.map((role) => (
                              <option key={role} value={role}>
                                {role}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td>
                          {profil.completude === null
                            ? "—"
                            : `${Math.round(profil.completude * 100)} % (${profil.remplies}/${profil.nb_lignes})`}
                        </td>
                        <td>
                          <span className={classeConfiance(profil.confiance)}>
                            {profil.confiance}
                          </span>
                        </td>
                        <td>
                          {profil.alertes.length === 0
                            ? "aucune"
                            : `${profil.alertes.length}`}
                          {profil.bloquants.length > 0 && (
                            <>
                              {" "}
                              <span className="badge badge-ambigu">bloquant</span>
                            </>
                          )}
                        </td>
                        <td>
                          <button
                            type="button"
                            onClick={() => {
                              setSelection(c.lettre);
                              setApplication(null);
                            }}
                          >
                            Valeurs
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className={avecAlertes > 0 ? "bandeau-avertissement" : "adresse"}>
              {avecAlertes > 0
                ? `${avecAlertes} colonne(s) portent une alerte : lisez-les avant de valider.`
                : "Aucune alerte sur ces colonnes : la validation peut se faire directement."}
            </p>
            <p className="adresse">
              Changer un type recalcule le profil de cette colonne : les
              valeurs qui ne passent pas le type choisi sont listées avec leur
              raison.
            </p>
          </section>

          {colonne && (
            <section className="carte">
              <h2>
                Colonne {colonne.lettre} —{" "}
                {choix[colonne.lettre]?.intitule || colonne.nom}
              </h2>
              <p className="adresse">
                {colonne.valeurs_totales} valeur(s) au total,{" "}
                {colonne.valeurs.length} affichée(s). Les valeurs fautives
                gardent leur texte d&apos;origine et leur raison.
              </p>
              {base && colonne.type !== base.type && (
                <p className="raison">
                  Profil recalculé pour le type «&nbsp;{colonne.type}&nbsp;» :{" "}
                  {colonne.fautives_total} valeur(s) fautive(s).
                </p>
              )}
              <div className="apercu">
                <table>
                  <thead>
                    <tr>
                      <th>Ligne</th>
                      <th>Valeur</th>
                      <th>Remarque</th>
                    </tr>
                  </thead>
                  <tbody>
                    {colonne.valeurs.map((valeur) => (
                      <tr
                        key={valeur.ligne}
                        className={valeur.raison ? "valeur-fautive" : ""}
                      >
                        <th>{valeur.ligne}</th>
                        <td>{valeur.valeur}</td>
                        <td className="valeur-raison">{valeur.raison ?? ""}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {colonne.alertes.length > 0 && (
                <ul>
                  {colonne.alertes.map((alerte) => (
                    <li key={alerte}>{alerte}</li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {colonne && colonne.dates && (
            <section className="carte">
              <h2>Dates de la colonne {colonne.lettre}</h2>
              <p>
                {colonne.dates.dates_reelles} date(s) Excel,{" "}
                {colonne.dates.dates_texte} date(s) écrite(s),{" "}
                {colonne.dates.series} numéro(s) de série,{" "}
                {colonne.dates.ambigues} ambiguë(s),{" "}
                {colonne.dates.non_lues} non lue(s).
              </p>
              {colonne.dates.questions.length === 0 && (
                <p className="adresse">
                  Aucune question : cette colonne ne présente pas
                  d&apos;ambiguïté.
                </p>
              )}
              {colonne.dates.questions.map((question) => (
                <div key={question.type} className="question">
                  <p>
                    {question.question}{" "}
                    <span className="adresse">
                      ({question.nb} valeur(s) concernée(s))
                    </span>
                  </p>
                  <ul>
                    {question.exemples.map((exemple) => (
                      <li key={exemple.ligne}>
                        ligne {exemple.ligne} «&nbsp;{exemple.valeur}&nbsp;»
                        {question.type === "jour_mois"
                          ? ` — jour puis mois : ${exemple["jj/mm"] ?? "illisible"} ; mois puis jour : ${exemple["mm/jj"] ?? "illisible"}`
                          : ` — ${exemple.date ?? "illisible"}`}
                      </li>
                    ))}
                  </ul>
                  <div className="boutons">
                    {question.type === "jour_mois" ? (
                      <>
                        <button
                          type="button"
                          onClick={() =>
                            void repondre(colonne.lettre, { jour_mois: "jj/mm" })
                          }
                        >
                          Jour puis mois (jj/mm)
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            void repondre(colonne.lettre, { jour_mois: "mm/jj" })
                          }
                        >
                          Mois puis jour (mm/jj)
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={() =>
                            void repondre(colonne.lettre, { series: true })
                          }
                        >
                          Oui, des dates Excel
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            void repondre(colonne.lettre, { series: false })
                          }
                        >
                          Non, des nombres
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ))}
              {noteDates && <p className="adresse">{noteDates}</p>}
              {reponses[colonne.lettre] && (
                <p>
                  Réponse gardée pour cette colonne :{" "}
                  {texteReponse(reponses[colonne.lettre])}.
                </p>
              )}
              {application && application.colonne === colonne.lettre && (
                <div>
                  <p>
                    {application.nb_converties} conversion(s) appliquée(s) ;{" "}
                    {application.restantes.length} valeur(s) laissée(s) telle(s)
                    quelle(s).
                  </p>
                  {application.conversions.length > 0 && (
                    <ul>
                      {application.conversions.slice(0, 5).map((c) => (
                        <li key={c.ligne}>
                          ligne {c.ligne} : «&nbsp;{c.avant}&nbsp;» → {c.apres}{" "}
                          ({c.regle})
                        </li>
                      ))}
                    </ul>
                  )}
                  {application.restantes.length > 0 && (
                    <ul>
                      {application.restantes.slice(0, 5).map((r) => (
                        <li className="raison" key={r.ligne}>
                          ligne {r.ligne} «&nbsp;{r.valeur}&nbsp;» : {r.raison}
                        </li>
                      ))}
                    </ul>
                  )}
                  <p className="adresse">
                    Cette réponse sera enregistrée avec le contrat à la
                    validation.
                  </p>
                </div>
              )}
            </section>
          )}

          <section className="carte">
            <h2>Lignes écartées</h2>
            {table.lignes_exclues.length === 0 ? (
              <p>Aucune ligne écartée.</p>
            ) : (
              <ul>
                {table.lignes_exclues.map((ligne) => (
                  <li key={ligne.ligne}>
                    ligne {ligne.ligne} — {ligne.raison}
                    {ligne.raison === RAISON_VOUS && (
                      <>
                        {" "}
                        <button
                          type="button"
                          disabled={chargement !== ""}
                          onClick={() =>
                            void recharger(
                              exclues.filter((numero) => numero !== ligne.ligne),
                            )
                          }
                        >
                          Remettre cette ligne
                        </button>
                      </>
                    )}
                  </li>
                ))}
              </ul>
            )}
            <p className="adresse">
              La détection écarte les lignes vides et les totaux. Vous pouvez
              écarter aussi une ligne de données : le profil de chaque colonne
              se recalcule sans elle, et le contrat garde son numéro.
            </p>
            <div className="boutons">
              <label htmlFor="ligne-a-ecarter">Numéro de ligne à écarter</label>
              <input
                id="ligne-a-ecarter"
                type="number"
                step={1}
                min={table.premiere_ligne}
                max={table.derniere_ligne}
                value={saisieLigne}
                onChange={(e) => setSaisieLigne(e.target.value)}
              />
              <button
                type="button"
                disabled={chargement !== "" || saisieLigne === ""}
                onClick={() => {
                  const numero = Number(saisieLigne);
                  if (!Number.isInteger(numero)) {
                    setErreur("le numéro de ligne doit être un entier");
                    return;
                  }
                  void recharger([...exclues, numero]).then((fait) => {
                    if (fait) {
                      setSaisieLigne("");
                    }
                  });
                }}
              >
                Écarter cette ligne
              </button>
            </div>
            {exclues.length > 0 && (
              <p className="adresse">
                Écartées par vous : {exclues.join(", ")}. Le tableau compte{" "}
                {table.nb_lignes} ligne(s) de données.
              </p>
            )}
          </section>

          <section className="carte">
            <h2>Valider le tableau</h2>
            <p>
              Valider construit le contrat de dataset avec les intitulés, types
              et rôles ci-dessus. Un conflit bloque la validation et dit quoi
              corriger.
            </p>
            {blocages.length > 0 ? (
              <div className="conflits">
                <p className="raison">
                  {blocages.length} conflit(s) bloquant(s) : la validation est
                  impossible tant qu&apos;ils sont là.
                </p>
                <ul>
                  {blocages.map((conflit) => (
                    <li key={`${conflit.lettre}-${conflit.message}`}>
                      <strong>Colonne {conflit.lettre}</strong> —{" "}
                      {conflit.message}.
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="adresse">
                Aucun conflit bloquant : tous les choix peuvent être tenus par
                les colonnes.
              </p>
            )}
            <button
              type="button"
              disabled={blocages.length > 0 || chargement !== ""}
              onClick={() => void valider()}
            >
              Valider le tableau
            </button>
          </section>

          {validation &&
            (validation.valide ? (
              <section className="carte carte-ok">
                <h2>Contrat prêt</h2>
                {validation.enregistrement ? (
                  <p>
                    Le contrat de dataset est valide et enregistré en version{" "}
                    <strong>{validation.enregistrement.version}</strong>.
                    {validation.enregistrement.nouvelle
                      ? ""
                      : " Cette version existait déjà : rien n'a été réécrit."}
                  </p>
                ) : (
                  <p>Le contrat de dataset est valide.</p>
                )}
                {(validation.colonnes_vides ?? []).length > 0 && (
                  <p className="adresse">
                    Colonne(s) laissée(s) hors du contrat, car sans aucune
                    valeur : {(validation.colonnes_vides ?? []).join(", ")}.
                    Choisissez-leur un type pour les y faire entrer.
                  </p>
                )}
                {Object.keys(reponses).length > 0 && (
                  <>
                    <h3>Réponses aux dates enregistrées</h3>
                    <ul>
                      {Object.entries(reponses).map(([lettre, reponse]) => (
                        <li key={lettre}>
                          colonne {lettre} — {texteReponse(reponse)}
                        </li>
                      ))}
                    </ul>
                  </>
                )}
                {versions.length > 0 && (
                  <>
                    <h3>Versions enregistrées</h3>
                    <ul>
                      {versions.map((v) => (
                        <li key={v.version}>
                          version {v.version}
                          {v.cree_le ? ` — ${v.cree_le}` : ""}
                          {v.colonnes === null
                            ? " — fichier illisible"
                            : ` — ${v.colonnes} colonne(s), ${v.lignes_exclues} ligne(s) exclue(s)`}
                          {v.probleme ? ` — ${v.probleme}` : ""}
                        </li>
                      ))}
                    </ul>
                  </>
                )}
                <pre>{JSON.stringify(validation.contrat, null, 2)}</pre>
              </section>
            ) : (
              <section className="carte carte-alerte">
                <h2>Validation bloquée</h2>
                <p className="raison">
                  Corrigez ces points, puis validez de nouveau :
                </p>
                <ul>
                  {validation.problemes.map((probleme, index) => (
                    <li key={`${probleme}-${index}`}>{probleme}</li>
                  ))}
                </ul>
              </section>
            ))}
        </>
      )}
    </main>
  );
}

export default function PageColonnes() {
  return (
    <Suspense
      fallback={
        <main>
          <p className="adresse">chargement…</p>
        </main>
      }
    >
      <Contenu />
    </Suspense>
  );
}
