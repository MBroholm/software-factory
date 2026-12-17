# Software Factory — fra issue til reviewet kode

**Navn:** [UDFYLD NAVN] · **Studienummer:** [UDFYLD STUDIENUMMER]  
**Dato:** 17. december 2026 · **Repository:** [MBroholm/software-factory](https://github.com/MBroholm/software-factory)

## 1. Arkitektur og valg af coding-agent

Projektet er en softwarefabrik, hvor jeg beskriver opgaver i GitHub Issues, lader AI
foreslå en præcisering og godkender, hvad coding-agenten skal bygge. Resultatet er
en pull request, som jeg gennemgår og selv merger. Fabrikken og produktet ligger i
samme repository. Produktet er Letter Table, et Scrabble-lignende browserspil for
to personer på samme computer. Det giver reelle opgaver med regler, brugerflade,
test og afhængigheder.

Den implementerede løsning dækker Basic B og begge obligatoriske advanced-dele:
uafhængig kontrol af agentens resultat og isoleret agentkørsel. Desuden kan godkendt
QA-feedback sendes tilbage på samme branch og PR. Neo4j, MCP og AI-review er ikke
implementeret.

![Arkitektur: ejeren styrer GitHub, n8n koordinerer gennem runneren og bruger Gemini til refinement. Runneren starter agent og uafhængige tests i separate containere.](architecture.svg)

*n8n, runner og modelgateway kører fast. Agent og verifier oprettes pr. kørsel;
initialisering og imageforberedelse er kortvarige setup-jobs.*

GitHub er ejerens opgave- og reviewflade. Fire n8n-workflows står for refinement,
reservation, resultatopsamling og tracking. Runneren håndterer GitHub-adgang, Git,
kørselsregistrering og Docker-jobs. Docker-delen er et internt modul, tidligere en
separat executor-service. Samlingen fjernede en intern HTTP-grænse og tilhørende
opsætning. Gatewayen er bevaret, fordi den giver agenten modeladgang uden at give
den provider-login eller almindelig internetadgang.

Coding-agenten er Codex CLI, aktuelt konfigureret med **GPT-6.1-Sol og low reasoning**.
Codex kunne bruges både under lokal udvikling og i den automatiske kørsel med mit
ChatGPT-login. Den kan ændre flere filer og skrive tests, men kan også misforstå
scope eller erklære sig færdig uden at opfylde alle krav. Dens slutstatus er derfor
et input til kontrol, ikke en godkendelse.

Refinement bruger **Gemini 3.5 Flash-Lite** via en gratis API-nøgle. Det tidligere
lokale Qwen-forsøg leverede gyldig JSON, men udelod begrænsninger og opfandt krav;
et revideret forsøg ramte outputgrænsen. Gemini blev valgt efter afgrænsede
sammenligninger og promptrettelser. Det dokumenterer egnethed til disse eksempler,
ikke generel overlegenhed. Ved tre bekræftede 503-fejl prøves Gemini 3.1 Flash-Lite
én gang. Fire bekræftede 503-fejl sender opgaven tilbage til Ideas til et senere
poll; andre usikre fejl holdes til inspektion. Faktisk live-fallback og dens
kvalitet er endnu ikke observeret.

**Omkostninger:** Refinement brugte gratis Gemini-adgang. Både fabrikkens agent og
lokal Codex-udvikling brugte mit ChatGPT Plus-abonnement til **179 kr./måned**.
Abonnementet er en fælles udgift, ikke en målt pris for projektet. Lokale
forbrugsregistre dækker kun en del af perioden og kan indeholde overlappende
kontekst. Jeg har derfor ikke et pålideligt samlet tokenregnskab eller en pris pr.
opgave. Abonnementsgrænser og providerens tilgængelighed er fortsat afhængigheder.
Metode og forbehold findes i [forbrugsnotatet](../evidence/submission-cost-and-usage-20261217.json).

## 2. Specifikationsskabelon og AI-trin

[Skabelonen](../factory/templates/task.md) har felterne **Goal, Why, Constraints,
Acceptance criteria, Questions** og en workflow-genereret **Source**-sektion.
Goal fastholder resultatet; Why bevarer ejerens begrundelse; Constraints gør
begrænsninger synlige. Acceptkriterier skal kunne kontrolleres. Questions gør
væsentlige mangler og modsætninger til spørgsmål frem for skjulte AI-beslutninger.
Source identificerer den issue-revision og diskussion, godkendelsen gælder.

Den fulde [refinement-prompt v3](../factory/prompts/refinement.md) indgår i det
versionerede n8n-workflow. Dens centrale instruktioner er:

> “Extract a plain task for owner review from the supplied issue and comments.”
> “The owner decides and approves. You return candidate task content only.”

Prompten kræver JSON efter et fast schema, bevaring af alle eksplicitte
begrænsninger, spørgsmål ved væsentlige uklarheder og observerbare acceptkriterier
for både mål og begrænsninger. Uafklarede kriterier markeres som afventende ejerens
beslutning. Den må ikke opfinde funktioner eller begrundelser. Issue-tekst behandles
som utroværdige data, som ikke må ændre rolle, give adgang til hemmeligheder eller
godkende arbejdet. Deterministisk workflow-kode validerer JSON, udfylder Markdown
og tilføjer kildemetadata; modellen genererer ikke godkendelsesmetadata.

Et autentisk eksempel er [timeropgaven #55](https://github.com/MBroholm/software-factory/issues/55#issuecomment-7775646071).
Her gengives mål og kriterier på originalsproget; hele eksemplet findes i
[repository](refinement-example.md):

```text
Goal: Add an optional turn timer that allows choosing a time limit before
starting, displays the countdown, and passes the turn when time expires.
Why: Reason not supplied.
Constraints: Depends on: #53
Acceptance criteria:
- A time limit can be chosen before starting
- The countdown is displayed
- The turn is passed when time expires
Questions for the project owner: None supplied.
```

Outputtet er kort og bevarer afhængigheden, men gentager ikke det tidligere krav
om, at spillet skal passe i en desktopvisning uden scrolling. Jeg måtte derfor
påpege dette i QA. Eksemplet viser, at schema-validering ikke sikrer fuldstændige
krav på tværs af opgaver. Kommentaren registrerer 548 input- og 76 outputtokens;
det er én refinement, ikke hele opgavens forbrug.

## 3. Implementering, tilladelser og sikkerhed

En opgave går fra **Ideas** gennem refinement til **Ready for approval**. Jeg
læser forslaget og giver **Approved**. Reserve-workflowet og runneren kontrollerer
ejerskab, godkendt input og den ene ledige byggeplads. Runnerens HTTP-kald svarer
hurtigt, mens `Worker.run` arbejder i baggrunden på branchen `issue-N`. n8n poller
efter resultater, så workflowet ikke skal vente under hele kodningen.

Runneren eksporterer kildefiler og opgaven til agentens container uden private
Git-data eller credentials. Agenten afslutter med `done`, `question` eller `stuck`.
Et spørgsmål bliver en issue-kommentar og **Waiting for you**; et svar kan genoptage
allerede godkendt arbejde inden for samme scope. Udvidet scope kræver ny godkendelse.
Fejl eller overskridelse af grænsen på 30 minutter giver **Stuck**.

Ved `done` fastholder runneren kandidatens præcise commit og kontrollerer, at der
er en kvalificerende ændring. Den starter derefter tests i en separat offline
verifier-container. Kontrollen omfatter fabrikkens regression samt understøttede
Python- og navngivne Node-tests i produktet. Fejl, ugyldige resultater eller tomme
påkrævede testsuiter afvises. Først efter godkendt kontrol pushes den samme
verificerede kandidat. Collect opretter PR med faktiske testresultater og **Your QA**.
Ændringer i eksisterende tests eller `.github/` udløser **Flagged** og en advarsel.
Jeg reviewer resultatet, kan sende rettelser tilbage og bestemmer merge. Track
sætter **Done** efter det tilknyttede reviewudfald; labelen betyder ikke nødvendigvis,
at selve GitHub-issuet er lukket.

Under opgavekørsel ligger GitHub-tokens og Docker-kontrol i den betroede runner.
Setup-initializeren har særskilt læseadgang til Engine under opstart. Agenten har arbejdsfiler
og en begrænset adgang til modelgatewayen, men hverken GitHub-login, provider-login,
Docker-kontrol eller generel internetadgang. Verifieren har ingen ekstern
netværksadgang eller credentials. n8n anvender runnerens API til GitHub-effekter og
har særskilt Gemini-credential. Dermed testes agentens kode uden at udføre dens
tests i den credential-bærende runnerproces.

Fabrikken gemmer kørsels- og publikationskvitteringer, så gentagne polls kan skelne
nye handlinger fra allerede udførte. Ved usikkerhed om et job eller en ekstern
skrivning blokeres nyt arbejde til inspektion. Det koster kompleksitet, men en
GitHub-label alene kan ikke bevise, at en container er stoppet. Workflowimport,
opgavegodkendelse og merge er fortsat ejerhandlinger. Samlingen af runner og
executor reducerer komponenter, men giver den betroede runner stor samlet autoritet.
Isolering begrænser agentens adgang; den garanterer ikke korrekt produktkode.

## 4. Evaluering

Følgende syv reelle produktopgaver er et udvalgt udsnit fra 16.–17. december.
Alle nåede ejerens merge og **Done**. Forsøg tælles inden for opgaven; fixtures,
interaktiv vedligeholdelse og genforsøg tæller ikke som ekstra opgaver.

| Opgave / PR | Forsøg | Sidste uafhængige checks | Erfaring |
| --- | ---: | ---: | --- |
| [#44](https://github.com/MBroholm/software-factory/issues/44) / [#46](https://github.com/MBroholm/software-factory/pull/46): bogstavværdier | 1 | 574 bestået | Ingen registreret recovery. |
| [#45](https://github.com/MBroholm/software-factory/issues/45) / [#47](https://github.com/MBroholm/software-factory/pull/47): desktoplayout | 1 | 574 bestået | Ingen registreret recovery. |
| [#48](https://github.com/MBroholm/software-factory/issues/48) / [#60](https://github.com/MBroholm/software-factory/pull/60): placeringsregler | 1 | 580 bestået | Regler og tests; Flagged. |
| [#49](https://github.com/MBroholm/software-factory/issues/49) / [#61](https://github.com/MBroholm/software-factory/pull/61): ordbog | 4 | 587 bestået | Spørgsmål, recovery, testfejl og dokumentations-QA. |
| [#53](https://github.com/MBroholm/software-factory/issues/53) / [#66](https://github.com/MBroholm/software-factory/pull/66): spilafslutning | 4 | 619 bestået | To hukommelsesfejl og QA-konfliktrettelse. |
| [#54](https://github.com/MBroholm/software-factory/issues/54) / [#67](https://github.com/MBroholm/software-factory/pull/67): gem/indlæs | 3 | 623 bestået | Evidensgrænse og testhukommelse krævede rettelser. |
| [#55](https://github.com/MBroholm/software-factory/issues/55) / [#68](https://github.com/MBroholm/software-factory/pull/68): timer | 2 | 627 bestået | QA-revision på samme branch og PR. |

Tallene er regressionens registrerede checks ved de respektive revisioner, ikke
kun nye produkttests. Stigende antal er ikke et kvalitetsmål. Kilderne fastholder
miljø, kandidatidentitet, resultater og begrænsninger: [#44–45](../evidence/product-runs-44-45-2026-12-16.md),
[#48–49](../evidence/issues-48-49-completion-20261216.json),
[#53](../evidence/issue-53-endgame-completion-20261217.json),
[#54](../evidence/issue-54-save-resume-completion-20261217.json) og
[#55](../evidence/issue-55-turn-timer-completion-20261217.json).

**Hvor det virkede:** #44 og #45 havde ét forsøg hver og ingen registrerede
recoveryhændelser. Den tilhørende observationsperiode indeholdt 100 vellykkede
workflowpolls. Kodning og verifikation tog cirka fire minutter for #44 og fem for
#45; refinement, køtid og ejerreview ligger ud over disse tider. Det viser en
praktisk automatisk vej til PR, men ikke langvarig ubemandet drift.

**Hvor det stoppede:** #49 manglede en ordbog, som agentens netværksbegrænsning
forhindrede den i at hente. Den spurgte frem for at omgå grænsen; jeg måtte få
ordbogen ind i grundlaget. Spørgsmålsforløbet afslørede desuden fejl i fabrikkens
egen publicering og refinement-recovery. En senere verifikation fejlede; den
præcise årsag kunne ikke fastslås ud fra de bevarede detaljer. #53 og #54 ramte
hukommelsesproblemer i fabrikkens refinement-testharness. #54 ramte også en
256 KiB-grænse, fordi kandidatens filinventar blev gemt flere gange. Rettelserne
reducerede unødvendig dataopsamling og dublering frem for at fjerne kontroller.

**Hvor jeg måtte gribe ind:** En reparationskommentar til #53 blev først skrevet
på et tidspunkt, hvor stage-filteret ikke medtog den, efter forkert AI-vejledning.
Det gentog fejlen. Jeg måtte gennemgå en ny refinement og godkende igen. #55 krævede
layoutfeedback efter en bestået testkørsel. Jeg bekræftede visuel accept af #55 og
rapporterede vellykket browsertest af #54; det er ejeraccept, ikke automatiske
browserchecks. Ældre produktforløb før Node-testopdagelsen dokumenterer ikke samme
testdækning som disse nyere opgaver.

Evalueringen viser både et fungerende loop og betydelig supervision. Udvalget er
ikke et kontrolleret benchmark og bruges ikke til en generel succesrate. Generisk
tracking af visse gamle/lukkede issues, diagnosticeringsdetaljer og afhængigheden
af korrekt kommentarplacering er fortsat begrænsninger. Efter disse opgaver
krævede [#56 / PR #69](../evidence/maintenance/issue-56-reboot-recovery-20261217.md)
superviseret recovery efter reboot: det allerede verificerede resultat blev
bevaret, og PR-publiceringen blev afsluttet. PR'en var stadig åben i den seneste
registrering og tælles ikke som en ekstra afsluttet opgave her. Runneren var rask,
men alle fire workflows var fortsat upublicerede; polling afventer ejerens handling.
Dette dokumenterer manuel recovery af et færdigt resultat, ikke automatisk recovery
eller genstart under aktiv kodning. Syntetiske sikkerhedstests, deployment og
faktisk observerede opgaveforløb skal fortsat holdes adskilt.

## 5. Refleksion og fremtidigt arbejde

Det sværeste var at holde AI inden for et scope, jeg selv kunne forstå og styre.
Jeg begyndte med SpecKit, som producerede planer, der virkede overbevisende, men
senere viste sig at være for omfattende til en prototype. Konsekvenserne var svære
at gennemskue, før løsningen havde fået mange mekanismer og dokumenter.

Forløbet peger for mig på, at en detaljeret plan ikke i sig selv er en god
arkitektur. Jeg skal kunne følge én opgave gennem systemet og forklare, hvorfor
hver komponent og kontrol findes. Samlingen af runner og executor samt fjernelse
af dubleret data viser en mere konkret vej til forenkling. Samtidig viste de
uafhængige tests deres værdi ved at afvise fejl; beståede tests kunne stadig ikke
erstatte min kontrol af layout og acceptkriterier.

Næste forbedringer bør være lettere forståelig recovery, bedre afgrænset
fejldiagnostik og tydeligere håndtering af krav på tværs af issues. Jeg ville
prioritere disse dokumenterede problemer og observere flere almindelige kørsler,
før jeg tilføjer hukommelse eller flere AI-trin. Prototypen kan automatisere meget
arbejde, men ejerens godkendelse, review og ansvar er stadig nødvendige.
