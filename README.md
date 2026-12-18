# Guichet unique réemploi

Moteur de recherche destiné aux particuliers, artisans, petites entreprises et associations, qui rassemble les stocks en ligne des ressourceries et plateformes françaises de matériaux de réemploi du bâtiment : recherche texte, familles, carte des lieux de stock, tri et filtre par distance (ville ou position de l'utilisateur), lien vers chaque annonce, petites annonces « je cherche / je propose ». Les gros gisements de chantier et les entreprises du BTP sont renvoyés vers Cyneo.

## Contenu du dépôt

| Dossier | Rôle |
| --- | --- |
| `docs/index.html` | La page du site (un seul fichier). |
| `docs/admin.html` | Page de modération des annonces (réservée au modérateur). |
| `docs/mentions.html` | Mentions légales et confidentialité (blancs à compléter). |
| `docs/config.js` | Adresse et clé publique de la base d'annonces Supabase. |
| `supabase/schema.sql` | Tables et règles d'accès de la base d'annonces. |
| `docs/data.json` | Le stock relevé. **Modifié uniquement par le relevé automatique.** |
| `collecteur/releve.py` | Lit les catalogues des plateformes. |
| `collecteur/normalize.py` | Les met au même format, classe par famille, rattache aux lieux de stock. |
| `collecteur/controle.py` | Refuse un relevé amputé (plateforme à zéro, total divisé par deux). |
| `.github/workflows/releve.yml` | Lance le relevé chaque lundi matin. |

## Mise en ligne (une seule fois)

1. **Settings → Pages** : Source « Deploy from a branch », branche `main`, dossier `/docs`. Le site est en ligne quelques minutes plus tard à l'adresse indiquée.
2. **Actions** : ouvrir l'onglet et autoriser les workflows s'il le demande. Pour tester tout de suite : « Relevé des stocks » → « Run workflow ».
3. Facultatif, un nom de domaine : **Settings → Pages → Custom domain**, puis un enregistrement CNAME chez le registrar.

## Au quotidien

- **Le stock** se met à jour seul chaque lundi. Si une plateforme ne renvoie rien, son stock précédent est repris, la page l'indique (« site injoignable lors du dernier relevé ») et le relevé affiche un avertissement : regarder le diagnostic dans le journal de l'étape « Relever les catalogues » et adapter son lecteur dans `collecteur/`. Si plus de deux plateformes sont muettes ou si le total chute de moitié, rien n'est publié et GitHub envoie un e-mail.
- **Améliorer la page** : modifier `docs/index.html` (directement sur GitHub, ou en le demandant à Claude). Le site se republie tout seul après chaque modification.
- **Ajouter une plateforme** : ajouter sa lecture dans `releve.py`, son traitement dans `normalize.py` (lieu, coordonnées), son nom dans `controle.py` (`SOURCES`) et sa fiche dans la liste `SRC` de `index.html`.

## Plateformes

Lues automatiquement : Articonnex (Shopify), Backacia (Shopify), Minéka (Odoo), Eco'Mat38 (Wix), RésoHabitat (Dolibarr).
En lien seulement : Cycle Up, Cyneo, Bâti Récup', Mat'low, La Réserve des Matériaux, La Grande Conserve, Opalis.

## Points d'attention

- Les données appartiennent aux plateformes : chaque article renvoie vers son annonce d'origine. Avant de rendre le site public, prévenir les plateformes concernées.
- Le classement par famille se fait par mots-clés (`FAMILLES` dans `normalize.py`) : à ajuster si des articles sont mal rangés.

## Annonces « Je cherche » / « Je propose »

Les annonces sont stockées dans une base Supabase. Tant que `docs/config.js` est vide, le site fonctionne sans elles.

- **Mise en route** : créer un projet Supabase (région UE), exécuter `supabase/schema.sql` dans le SQL Editor, renseigner l'URL du site dans Authentication → URL Configuration, puis copier l'URL du projet et la clé publique (anon / publishable) dans `docs/config.js`.
- **Modérateur** : se connecter une fois sur le site, puis exécuter dans le SQL Editor la requête en fin de `schema.sql` avec son adresse e-mail.
- **Modérer** : ouvrir `admin.html` sur le site.
- **Règles d'accès** (testées) : un visiteur ne voit que les annonces validées et non expirées, jamais les coordonnées ; un utilisateur connecté voit les coordonnées des annonces en ligne ; un auteur ne peut ni valider ses annonces ni toucher à celles des autres ; une annonce modifiée après validation repasse en attente ; durée de vie 90 jours.
