export default function Page() {
  return (
    <main>
      <p className="etape">Phase 0 — socle technique</p>
      <h1>Dashboard Excel</h1>
      <section className="carte">
        <p>
          Cette page confirme que l&apos;interface démarre. Elle n&apos;affiche aucune donnée :
          les visuels viendront uniquement des fichiers que vous importerez.
        </p>
        <p>
          Le serveur de calcul tourne séparément, sur <code>127.0.0.1:8000</code>. Le branchement
          de cette page sur son point de contrôle <code>/health</code> est l&apos;étape suivante.
        </p>
      </section>
    </main>
  );
}
