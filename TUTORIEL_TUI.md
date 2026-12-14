# Tutoriel — interface chat en Textual

Tutoriel pas à pas pour construire l'interface conversationnelle de l'assistant.
Chaque étape produit quelque chose qui tourne. On commence par le chat seul ;
le panneau de notes viendra ensuite.

- Version de Textual utilisée : 8.x
- Version de Pydantic AI : 2.77
- Python : 3.14

## Sommaire

- [Ce qu'on construit](#ce-quon-construit)
- [Étape 0 — Installer Textual](#étape-0--installer-textual)
- [Étape 1 — La plus petite app possible](#étape-1--la-plus-petite-app-possible)
- [Comprendre `yield`](#comprendre-yield)
- [Étape 2 — Champ de saisie et zone de conversation](#étape-2--champ-de-saisie-et-zone-de-conversation)
- [Étape 3 — Réponse complète et loader (sans stream)](#étape-3--réponse-complète-et-loader-sans-stream)
- [Étape 4 — Sortir l'agent de `main.py`](#étape-4--sortir-lagent-de-mainpy)
- [Étape 5 — Brancher le vrai agent, sans stream](#étape-5--brancher-le-vrai-agent-sans-stream)
- [Étape 6 — Passer au streaming](#étape-6--passer-au-streaming)
- [Étape 7 — Exercices de vérification](#étape-7--exercices-de-vérification)
- [Pièges à connaître](#pièges-à-connaître)
- [Prochaine étape](#prochaine-étape)
- [Journal de progression](#journal-de-progression)

---

## Ce qu'on construit

```
┌ Chat ────────────────────────────── qwen3:4b ─┐
│ Vous : Crée une note pour acheter du café     │
│                                               │
│ 🔧 ajouter_note                               │
│ ✓ Note enregistrée                            │
│                                               │
│ C'est noté ! J'ai enregistré la note…         │
├───────────────────────────────────────────────┤
│ > _                                           │
└───────────────────────────────────────────────┘
 esc interrompre   ctrl+l nouvelle conv.   ctrl+q quitter
```

Principes de départ :

- Une app Textual est **async** (asyncio). Pydantic AI aussi : les deux s'accordent bien.
- L'UI ne doit **jamais** être bloquée : tout appel réseau passe par un *worker*.
- On décrit l'écran avec `compose()` (l'arbre de widgets) et du CSS.

---

## Étape 0 — Installer Textual

```bash
uv add textual
uv run python -c "import textual; print(textual.__version__)"
```

Tu dois obtenir une version 8.x.

---

## Étape 1 — La plus petite app possible

Crée `src/jarvis_tui/tui/__init__.py` (vide), puis
`src/jarvis_tui/tui/chat.py` :

```python
from textual.app import App, ComposeResult
from textual.widgets import Footer, Header, Static


class ChatApp(App):
    TITLE = "Assistant"
    SUB_TITLE = "professeur d'instrument"
    BINDINGS = [("ctrl+q", "quit", "Quitter")]

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Bonjour 👋")
        yield Footer()


app = ChatApp()

if __name__ == "__main__":
    app.run()
```

```bash
uv run python -m jarvis_tui.tui.chat
```

### Ce que fait ce code

1. `ChatApp` hérite de `App` : c'est Textual qui possède la boucle d'événements.
2. `TITLE` / `SUB_TITLE` sont lus par `Header()`.
3. `BINDINGS` associe une touche à une action (`action_<nom>`). `"quit"` existe
   déjà dans `App`, inutile de l'écrire. `Footer()` affiche le raccourci tout seul.
4. `compose()` décrit les enfants de l'écran.
5. `app.run()` démarre tout.

Au lancement, Textual :

1. crée une `Screen` (l'écran racine) ;
2. appelle `compose()` pour récupérer les widgets enfants ;
3. les monte (les attache à l'écran) dans l'ordre ;
4. applique le layout par défaut (vertical : l'un sous l'autre) ;
5. entre dans la boucle d'événements : touches, clics, redessins.

### Pourquoi `app = ChatApp()` en plus du `if __name__`

- La CLI `textual run --dev chat.py` cherche une variable `app` dans le module.
- `if __name__ == "__main__"` permet `python -m ...tui.chat`.

---

## Comprendre `yield`

### Une fonction avec `yield` ne s'exécute pas quand on l'appelle

```python
def phrases():
    print("début")
    yield "un"
    print("milieu")
    yield "deux"
    print("fin")


g = phrases()     # rien ne s'affiche : le corps n'a pas encore tourné
print(g)          # <generator object phrases at 0x...>
```

`phrases()` retourne un **générateur** : un objet qui sait *où il en est* dans
la fonction. Le corps ne démarre qu'au premier `next()` :

```python
print(next(g))    # affiche "début" puis "un"
print(next(g))    # affiche "milieu" puis "deux"
print(next(g))    # affiche "fin" puis lève StopIteration
```

Mentalement : `yield` = **« produis cette valeur et mets la fonction en pause
ici »**. Le prochain `next()` la réveille exactement à cet endroit, pas au début.

```
appel ──► [pause au 1er yield] ──► next() ──► [pause au 2e yield] ──► next() ──► StopIteration
```

Une boucle `for` fait des `next()` pour toi, jusqu'à `StopIteration` :

```python
for p in phrases():
    print("reçu :", p)

# début
# reçu : un
# milieu
# reçu : deux
# fin
```

### Pourquoi un générateur et pas une liste ?

Les deux marchent : `ComposeResult` vaut `Iterable[Widget]`, donc ceci est
strictement équivalent :

```python
def compose(self) -> ComposeResult:
    return [Header(), Static("Bonjour 👋"), Footer()]
```

Mais avec `yield`, on peut **décider en cours de route** :

```python
def compose(self):
    yield Header()
    for note in self.notes:          # une ligne par note
        yield Static(note.titre)
    if self.aide_visible:            # widget conditionnel
        yield Static("Aide : tapez /notes")
    yield Footer()
```

Avec un `return`, il faudrait construire la liste à la main avant de la rendre.
Le générateur construit **au fil de l'eau**, et c'est le style canonique de
Textual. Il existe même une syntaxe qui n'existe que grâce à ça :

```python
from textual import containers


def compose(self):
    yield Header()
    with containers.Horizontal():    # les yield internes ont ce parent
        yield Static("gauche")
        yield Static("droite")
    yield Footer()
```

### Ce que Textual fait exactement

Le code de Textual ressemble à ceci (simplifié d'après `textual.compose`) :

```python
iter_compose = iter(self.compose())
while True:
    try:
        child = next(iter_compose)      # réveille ton générateur
    except StopIteration:
        break                           # plus rien à composer
    # ... vérifie que child est bien un Widget, l'attache à l'écran ...
```

Autrement dit : **Textual consomme ton générateur widget par widget**. Chaque
`yield` = « voici le prochain enfant de cet écran ». C'est pour cette raison que
la signature est un itérable et pas une liste.

Deux conséquences pratiques :

- `Header()`, `Static("Bonjour")`, `Footer()` sont instanciés **au moment où
  l'exécution atteint la ligne**, pas à l'appel de `compose()`.
- Si tu `yield` autre chose qu'un `Widget` (par exemple une chaîne), Textual lève
  `MountError: Can't mount <class 'str'>`.

### `compose()` n'est pas `mount()`

| | Quand | Rôle |
|---|---|---|
| `compose()` | une fois, au montage de l'écran | **déclaratif** : structure de départ |
| `mount()` | à tout moment | **impératif** : ajout à chaud (un message) |

À l'étape 2, la conversation est vide au `compose()` et chaque message arrive
par `mount()`.

### Vérifie que tu as compris

1. Dans `compose()`, remplace `yield` par `return` avec les trois widgets.
   Ça marche ? Pourquoi ?
2. Que se passe-t-il si tu écris `yield "Bonjour"` ?
3. Combien de fois le corps de `compose()` est-il exécuté dans la vie de l'app ?
4. Si tu ajoutes `yield Static("avant footer")` **après** `yield Footer()`, où
   apparaît le texte ?

Réponses : 1) oui, `Iterable[Widget]` accepte une liste ; 2) `MountError` ;
3) une seule fois, au montage ; 4) sous le footer — d'où l'usage de mettre
`Footer` en dernier.

---

## Étape 2 — Champ de saisie et zone de conversation

Remplace la classe par ceci :

```python
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Header, Input, Static


class ChatApp(App):
    TITLE = "Assistant"
    SUB_TITLE = "professeur d'instrument"
    BINDINGS = [("ctrl+q", "quit", "Quitter")]

    CSS = """
    Screen { layout: vertical; }
    #conversation { height: 1fr; padding: 0 1; }
    .user {
        background: $primary 15%;
        padding: 0 1;
        margin: 1 0 1 12;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        yield VerticalScroll(id="conversation")
        yield Input(placeholder="Écrivez votre message…", id="prompt")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#prompt", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        texte = event.value.strip()
        if not texte:
            return
        event.input.value = ""
        conversation = self.query_one("#conversation", VerticalScroll)
        conversation.mount(Static(texte, classes="user"))
        conversation.anchor()


app = ChatApp()

if __name__ == "__main__":
    app.run()
```

**À observer :** ton message s'empile à droite, la zone scrolle, `Entrée` vide le
champ, le focus est sur l'input au démarrage.

| Élément | Rôle |
|---|---|
| `on_input_submitted` | Textual appelle `on_<nom_du_message>` automatiquement |
| `query_one(selector, Type)` | récupère un widget, comme `querySelector` |
| `mount()` | ajoute un widget à chaud |
| `anchor()` | recolle le scroll en bas quand le contenu grandit |
| `height: 1fr` | prend tout l'espace restant |
| `on_mount` | appelé quand l'app est montée (focus initial) |

### Plusieurs inputs : qui a parlé ?

`on_input_submitted` ne sait pas de quel input vient l'événement : c'est le
**message** qui porte l'info, et il **remonte l'arbre** (bubbling) jusqu'à l'app.

```python
def on_input_submitted(self, event: Input.Submitted) -> None:
    print(event.input)   # le widget Input qui a posté
    print(event.value)   # le texte au moment de l'Entrée
```

L'arbre étant `App → Screen → Input`, tout `Input.Submitted` finit sur l'app.
Trois façons de cibler :

```python
# 1. tester l'émetteur
def on_input_submitted(self, event: Input.Submitted) -> None:
    match event.input.id:
        case "prompt":
            self.envoyer_message(event.value)
        case "recherche":
            self.filtrer_notes(event.value)


# 2. décorateur @on + sélecteur CSS sur le control (recommandé)
from textual import on

@on(Input.Submitted, "#prompt")
def envoyer_message(self, event: Input.Submitted) -> None:
    ...


# 3. widget dédié qui poste un message métier
class ChampChat(Input):
    class Envoye(Message):
        def __init__(self, texte: str) -> None:
            self.texte = texte
            super().__init__()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()                 # ne remonte pas au parent
        self.post_message(self.Envoye(event.value))
```

À retenir :

- `event.stop()` empêche la remontée (sinon widget **et** app traitent le message).
- `event.value` est un **instantané** : on peut vider le champ juste après sans
  perdre le texte.
- `Input.Submitted` → `on_input_submitted` (nom dérivé de la classe du message).
- Avec un seul input, pas besoin de filtre ; dès qu'il y en a deux, `@on`.

---

## Étape 3 — Réponse complète et loader (sans stream)

Premier cycle complet, le plus simple : j'envoie, un loader s'affiche, la
réponse arrive d'un coup. Toujours pas de LLM, pour valider l'UI seule.

Piège classique : mettre `await agent.run(...)` directement dans
`on_input_submitted` gèlerait l'interface. On passe par un **worker** : une
coroutine lancée par Textual, qui ne bloque pas la saisie.

```python
import asyncio

from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Header, Input, Static


class ChatApp(App):
    TITLE = "Assistant"
    SUB_TITLE = "professeur d'instrument"
    BINDINGS = [("ctrl+q", "quit", "Quitter")]

    CSS = """
    Screen { layout: vertical; }
    #conversation { height: 1fr; padding: 0 1; }
    .user {
        background: $primary 15%;
        padding: 0 1;
        margin: 1 0 1 12;
    }
    .chargement { color: $text 60%; }
    .erreur { color: $error; }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        yield VerticalScroll(id="conversation")
        yield Input(placeholder="Écrivez votre message…", id="prompt")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#prompt", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        texte = event.value.strip()
        if not texte:
            return
        event.input.value = ""
        self.afficher(texte, classes="user")
        self.repondre(texte)          # lance le worker, rend la main tout de suite

    def afficher(self, contenu: str, classes: str = "") -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        conversation.mount(Static(contenu, classes=classes))
        conversation.anchor()

    @work(exclusive=True)
    async def repondre(self, texte: str) -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        prompt = self.query_one("#prompt", Input)

        chargement = Static("⏳ Je réfléchis…", classes="chargement")
        await conversation.mount(chargement)
        conversation.anchor()
        prompt.disabled = True

        try:
            await asyncio.sleep(1.5)      # simule l'appel réseau
            self.afficher(f"Vous avez dit : {texte}. Voici une réponse complète.")
        except Exception as erreur:
            self.afficher(f"⚠️ {erreur}", classes="erreur")
        finally:
            if chargement.is_mounted:
                await chargement.remove()
            prompt.disabled = False
            prompt.focus()


app = ChatApp()

if __name__ == "__main__":
    app.run()
```

**À observer :**

- Le loader apparaît sous ton message pendant 1,5 s, puis disparaît et la réponse
  s'affiche d'un bloc.
- Tu peux **déplacer le curseur et scroller pendant l'attente** : l'UI n'est pas
  bloquée.
- Le champ est désactivé pendant l'attente, puis reprend le focus.

**Concepts :**

- `@work` transforme une méthode `async` en tâche de fond gérée par l'app.
- `exclusive=True` : un nouveau run annule le précédent. Si tu renvoies un message
  pendant l'attente, le premier est interrompu.
- `mount()` / `remove()` : on ajoute le loader, puis on le retire. `is_mounted`
  évite de retirer deux fois.
- `prompt.disabled` : un État simple pour empêcher un double envoi.
- Le `finally` est important : même si l'appel échoue ou est annulé, le champ
  redevient utilisable.

### Variante : un vrai spinner animé

Textual fournit `LoadingIndicator`. Son CSS par défaut occupe tout l'espace, il
faut le contraindre :

```python
from textual.widgets import LoadingIndicator

chargement = LoadingIndicator(classes="chargement")
```

```css
.chargement { height: 1; min-height: 1; width: auto; }
```

Pour un tutoriel, le `Static("⏳ …")` est plus prévisible ; garde le spinner pour
plus tard si le rendu te plaît.

### Pourquoi on s'arrête là pour l'instant

La version sans stream suffit à valider la boucle. Ses limites :

- on attend la réponse **entière** : sur une longue réponse, le loader tourne
  longtemps ;
- les **appels d'outils sont invisibles** : l'utilisateur ne voit pas que
  l'agent consulte l'heure ou écrit une note ;
- impossible d'interrompre proprement une réponse en cours.

C'est exactement ce que le streaming règle, à l'étape 6. Avant ça, on branche le
vrai agent (étapes 4 et 5).

---

## Étape 4 — Sortir l'agent de `main.py`

`main.py` mélange trois choses : les instructions, le modèle, le serveur web. On
isole la fabrique d'agent pour que web et TUI partagent le même agent.

`src/jarvis_tui/agent.py` :

```python
import os

from pydantic_ai import Agent
from pydantic_ai.capabilities import LocalWorkspace, WebFetch, WebSearch
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.providers.ollama import OllamaProvider
from pydantic_ai_harness import Skills

from jarvis_tui.tools import TOOLS

INSTRUCTIONS = """ ...copie le texte de main.py... """


def build_agent() -> Agent:
    modele = OllamaModel(
        os.getenv("LLM_MODEL", "qwen3:4b"),
        provider=OllamaProvider(base_url="http://127.0.0.1:11434/v1"),
    )
    return Agent(
        model=modele,
        instructions=INSTRUCTIONS,
        capabilities=[
            LocalWorkspace("."),
            Skills(".agents/skills"),
            WebSearch(native=False, local="duckduckgo"),
            WebFetch(local=True),
        ],
        tools=TOOLS,
    )
```

`main.py` devient :

```python
import logfire
from jarvis_tui.agent import build_agent

logfire.configure()
logfire.instrument_pydantic_ai()

app = build_agent().to_web()
```

### Piège : la console casse la TUI

⚠️ **Ne mets pas `logfire.configure()` dans `agent.py`.** Logfire écrit sur la
sortie standard, ce qui casse l'affichage de la TUI. Même problème avec les
`print()` : `journal()` dans `tools.py` écrit sur `stderr` à chaque appel
d'outil. À corriger :

```python
# tools.py
import logging

log = logging.getLogger("outils")


def journal(message: str) -> None:
    log.info(message)
```

```python
# dans le bloc __main__ de chat.py, avant app.run()
import logging

logging.basicConfig(filename=".assistant.log", level=logging.INFO)
```

**Leçon :** une TUI occupe l'écran entier. Le moindre `print` / `stderr` / log
console la corrompt. Tout ce qui parle doit écrire dans un fichier ou dans un
widget.

---

## Étape 5 — Brancher le vrai agent, sans stream

L'UI est validée avec un faux agent. On remplace juste le corps du worker par
l'appel réel. `agent.run()` est **async** : c'est précisément pour ça qu'on est
dans un worker.

Deux ajouts dans la classe :

```python
from jarvis_tui.agent import build_agent
from textual.widgets import Markdown


    def __init__(self) -> None:
        super().__init__()
        self.agent = build_agent()
        self.historique = []

    @work(exclusive=True)
    async def repondre(self, texte: str) -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        prompt = self.query_one("#prompt", Input)

        chargement = Static("⏳ Je réfléchis…", classes="chargement")
        await conversation.mount(chargement)
        conversation.anchor()
        prompt.disabled = True

        try:
            resultat = await self.agent.run(texte, message_history=self.historique)
            self.historique = resultat.all_messages()
            await conversation.mount(Markdown(resultat.output))
        except Exception as erreur:
            self.afficher(f"⚠️ {erreur}", classes="erreur")
        finally:
            if chargement.is_mounted:
                await chargement.remove()
            prompt.disabled = False
            prompt.focus()
            conversation.anchor()
```

Points à noter :

- `resultat.output` : la réponse texte finale.
- `resultat.all_messages()` : l'historique complet (messages utilisateur, appels
  d'outils, résultats). C'est ce qui donne la mémoire. Sans ça, chaque question
  repart de zéro.
- `Markdown(...)` plutôt que `Static(...)` : le rendu des titres, listes et blocs
  de code (les tablatures !) est correct.
- Le loader est retiré dans le `finally`, donc même en cas d'erreur.

Test : `ollama serve`, puis « Quelle heure est-il ? ». La réponse arrive d'un
coup après une pause. Les appels d'outils ne sont pas visibles : on ne voit que
le résultat final.

### Ce qu'il manque encore

- On attend la réponse **entière** : le loader tourne parfois plusieurs secondes.
- Les **outils sont invisibles** : pas de trace de `heure` ou `ajouter_note`.
- Impossible d'interrompre proprement une réponse en cours.

C'est ce que le streaming règle maintenant.

---

## Étape 6 — Passer au streaming

On remplace le worker de l'étape précédente par la boucle d'événements de
Pydantic AI. Fichier complet :

```python
import asyncio
import logging
from contextlib import suppress

from pydantic_ai import AgentRunResultEvent
from pydantic_ai.messages import (
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    PartDeltaEvent,
    PartStartEvent,
    TextPart,
    TextPartDelta,
)
from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Header, Input, Markdown, Static

from jarvis_tui.agent import build_agent


class ChatApp(App):
    TITLE = "Assistant"
    SUB_TITLE = "professeur d'instrument"
    BINDINGS = [
        ("escape", "annuler", "Annuler"),
        ("ctrl+l", "effacer", "Nouvelle conversation"),
        ("ctrl+q", "quit", "Quitter"),
    ]

    CSS = """
    Screen { layout: vertical; }
    #conversation { height: 1fr; padding: 0 1; }
    .user {
        background: $primary 15%;
        padding: 0 1;
        margin: 1 0 1 12;
    }
    .erreur { color: $error; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.agent = build_agent()
        self.historique = []
        self._worker = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield VerticalScroll(id="conversation")
        yield Input(placeholder="Écrivez votre message…", id="prompt")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#prompt", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        texte = event.value.strip()
        if not texte:
            return
        event.input.value = ""
        self.afficher(texte, classes="user")
        self._worker = self.repondre(texte)

    def afficher(self, contenu: str, classes: str = "") -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        conversation.mount(Static(contenu, classes=classes))
        conversation.anchor()

    def action_annuler(self) -> None:
        if self._worker is not None:
            self._worker.cancel()

    def action_effacer(self) -> None:
        self.query_one("#conversation", VerticalScroll).remove_children()
        self.historique = []

    @work(exclusive=True, group="agent")
    async def repondre(self, texte: str) -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        message = Markdown()
        await conversation.mount(message)
        conversation.anchor()

        flux = Markdown.get_stream(message)
        try:
            async with self.agent.run_stream_events(
                texte, message_history=self.historique
            ) as run:
                async for evenement in run:
                    match evenement:
                        case PartStartEvent(part=TextPart(content=txt)) if txt:
                            await flux.write(txt)
                        case PartDeltaEvent(delta=TextPartDelta(content_delta=txt)) if txt:
                            await flux.write(txt)
                        case FunctionToolCallEvent(part=partie):
                            await flux.write(f"\n\n> 🔧 `{partie.tool_name}`\n\n")
                        case FunctionToolResultEvent(part=partie):
                            await flux.write(f"> ✓ {partie.content}\n\n")
                        case AgentRunResultEvent(result=resultat):
                            self.historique = resultat.all_messages()
        except asyncio.CancelledError:
            raise
        except Exception as erreur:
            self.afficher(f"⚠️ {erreur}", classes="erreur")
        finally:
            with suppress(asyncio.CancelledError):
                await flux.stop()
            conversation.anchor()


app = ChatApp()

if __name__ == "__main__":
    logging.basicConfig(filename=".assistant.log", level=logging.INFO)
    app.run()
```

Test avec Ollama :

```bash
ollama serve                      # si pas déjà lancé
ollama pull qwen3:4b
uv run python -m jarvis_tui.tui.chat
```

Puis demande : « Quelle heure est-il ? » (outil `heure`), « Crée une note :
acheter du café » (outil `ajouter_note`).

### Ce qui se passe, dans l'ordre

1. Le modèle commence à répondre → `PartStartEvent` avec les premiers mots.
   ⚠️ Si tu ne traites que `PartDeltaEvent`, tu perds le début du texte —
   erreur classique.
2. Chaque token suivant → `PartDeltaEvent`, écrit dans le même document Markdown.
3. Il décide d'appeler un outil → `FunctionToolCallEvent`, ligne de citation `> 🔧`.
4. L'outil s'exécute → `FunctionToolResultEvent`, ligne `> ✓`.
5. Le modèle reprend → nouveaux `PartDeltaEvent` **dans le même document**,
   donc l'ordre texte/outil est correct.
6. Fin du run → `AgentRunResultEvent`, on mémorise l'historique.

La ligne `self.historique = resultat.all_messages()` est ce qui donne la mémoire
au chat. Sans elle, chaque message repart de zéro.

### Bonus : qwen3 « réfléchit »

Un modèle de raisonnement peut émettre des `ThinkingPart` avant sa réponse. Ils
sont ignorés par le `match` ci-dessus. Si tu veux les afficher, ajoute :

```python
from pydantic_ai.messages import ThinkingPart, ThinkingPartDelta

case PartStartEvent(part=ThinkingPart(content=txt)) if txt:
    await flux.write(f"> *{txt}*")
```

---

## Étape 7 — Exercices de vérification

1. **Thème** : `ctrl+b` pour basculer clair/sombre (`self.theme = "textual-light"`).
2. **Statut** : ajoute un `Static(id="statut")` au-dessus de l'input, affiche
   « en cours… » au début du worker et vide-le à la fin.
3. **Arguments d'outil** : affiche `partie.args` dans la ligne 🔧 (JSON brut,
   souvent long — tu verras pourquoi on voudra le tronquer).
4. **Compteur** : après `AgentRunResultEvent`, affiche
   `resultat.usage.total_tokens` dans le `SUB_TITLE`.

Si les 4 marchent, tu maîtrises : compose, CSS, messages, workers, streaming,
cycle de vie d'un run.

---

## Pièges à connaître

| Symptôme | Cause |
|---|---|
| Écran qui clignote / caractères parasites | un `print()` ou un log console (`journal()`) |
| Rien ne s'affiche, pas d'erreur | le worker a planté ; `textual run --dev` pour voir la console |
| `ModuleNotFoundError: jarvis_tui` | lancer depuis la racine du dépôt, `uv sync` |
| Erreur de connexion | Ollama n'écoute pas : `curl http://127.0.0.1:11434/api/tags` |
| Réponse qui démarre au milieu d'un mot | `PartStartEvent` non géré |
| Le modèle « oublie » le message précédent | `self.historique` non mis à jour |
| `MountError: Can't mount <class 'str'>` | un `yield`/`mount` reçoit une chaîne au lieu d'un `Widget` |

Debug visuel :

```bash
uv add --dev textual-dev
uv run textual run --dev src/jarvis_tui/tui/chat.py
```

Ouvre les DevTools (console, arbre de widgets, CSS en direct).

---

## Prochaine étape

Une fois le chat stable, on ajoute :

- une note = un fichier `notes/<date>-<slug>.md` (au lieu d'un `notes.txt` unique) ;
- un panneau droit `Notes / Exercices` ;
- l'ouverture du fichier créé par l'outil dans un `DocumentScreen`
  (`MarkdownViewer`, lecture seule) ;
- une palette `ctrl+o` pour ouvrir n'importe quel document.

C'est là que l'interface prend sa valeur : quand l'agent dit « c'est noté », le
document s'ouvre à côté.

---

## Journal de progression

- [ ] Étape 0 — Textual installé
- [ ] Étape 1 — squelette affiché, `ctrl+q` fonctionne
- [ ] `yield` compris (exercices de la section)
- [ ] Étape 2 — saisie + messages empilés
- [ ] Étape 3 — réponse complète + loader, UI réactive
- [ ] Étape 4 — `agent.py` extrait, `journal()` en `logging`
- [ ] Étape 5 — vraie réponse avec `agent.run()` + mémoire (`historique`)
- [ ] Étape 6 — stream, outils visibles, annulation
- [ ] Étape 7 — les 4 exercices
