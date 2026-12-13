-- Guichet unique réemploi — annonces « Je cherche » / « Je propose »
-- À coller une seule fois dans Supabase : SQL Editor → New query → Run.

-- ---------- Administrateurs (modération) ----------
create table if not exists public.admins (
  user_id uuid primary key references auth.users (id) on delete cascade
);
alter table public.admins enable row level security;
-- personne ne lit ni n'écrit cette table depuis le site ; on la remplit dans le SQL Editor

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.admins where user_id = auth.uid());
$$;

-- ---------- Annonces ----------
create table if not exists public.annonces (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null default auth.uid() references auth.users (id) on delete cascade,
  type        text not null check (type in ('offre', 'demande')),
  titre       text not null check (char_length(titre) between 3 and 120),
  famille     text not null default 'Autres',
  description text check (char_length(description) <= 2000),
  quantite    text check (char_length(quantite) <= 80),
  etat        text check (char_length(etat) <= 80),
  prix        numeric check (prix >= 0),
  commune     text not null check (char_length(commune) <= 120),
  code_postal text check (char_length(code_postal) <= 10),
  lat         double precision,
  lng         double precision,
  date_cle    date,                -- disponible le (offre) / besoin pour le (demande)
  statut      text not null default 'en_attente'
              check (statut in ('en_attente', 'valide', 'refuse', 'retire')),
  motif_refus text,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  expires_at  timestamptz not null default now() + interval '90 days'
);
create index if not exists annonces_public_idx on public.annonces (statut, expires_at);
alter table public.annonces enable row level security;

-- Lecture : annonces validées et non expirées pour tout le monde ;
-- l'auteur voit les siennes ; l'administrateur voit tout.
drop policy if exists annonces_select on public.annonces;
create policy annonces_select on public.annonces for select using (
  (statut = 'valide' and expires_at > now())
  or user_id = auth.uid()
  or public.is_admin()
);

-- Dépôt : utilisateur connecté, en son nom, toujours en attente de validation.
drop policy if exists annonces_insert on public.annonces;
create policy annonces_insert on public.annonces for insert to authenticated
  with check (user_id = auth.uid() and statut = 'en_attente');

-- Modification : l'auteur (ses annonces) ou l'administrateur.
drop policy if exists annonces_update on public.annonces;
create policy annonces_update on public.annonces for update to authenticated
  using (user_id = auth.uid() or public.is_admin())
  with check (user_id = auth.uid() or public.is_admin());

drop policy if exists annonces_delete on public.annonces;
create policy annonces_delete on public.annonces for delete to authenticated
  using (user_id = auth.uid() or public.is_admin());

-- Garde-fous côté serveur pour les modifications faites par l'auteur :
-- il ne peut pas se valider lui-même ; s'il modifie le contenu d'une annonce
-- validée, elle repasse en attente ; prolongation limitée à 90 jours.
create or replace function public.annonces_garde() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  new.updated_at := now();
  if public.is_admin() then
    return new;
  end if;
  new.user_id := old.user_id;
  new.motif_refus := old.motif_refus;
  if new.statut not in ('en_attente', 'retire') and new.statut is distinct from old.statut then
    raise exception 'Seul le modérateur peut valider ou refuser une annonce';
  end if;
  if (new.titre, new.description, new.quantite, new.etat, new.prix, new.commune, new.famille, new.type)
     is distinct from
     (old.titre, old.description, old.quantite, old.etat, old.prix, old.commune, old.famille, old.type)
     and old.statut = 'valide' then
    new.statut := 'en_attente';
  end if;
  if new.expires_at > now() + interval '90 days' then
    new.expires_at := now() + interval '90 days';
  end if;
  return new;
end $$;
drop trigger if exists annonces_garde on public.annonces;
create trigger annonces_garde before update on public.annonces
  for each row execute function public.annonces_garde();

-- ---------- Coordonnées (séparées, jamais publiques) ----------
-- Visibles seulement par un utilisateur connecté, et seulement pour une annonce validée.
create table if not exists public.contacts (
  annonce_id uuid primary key references public.annonces (id) on delete cascade,
  nom        text not null check (char_length(nom) <= 120),
  structure  text check (char_length(structure) <= 120),
  email      text not null check (char_length(email) <= 200),
  telephone  text check (char_length(telephone) <= 30)
);
alter table public.contacts enable row level security;

drop policy if exists contacts_select on public.contacts;
create policy contacts_select on public.contacts for select to authenticated using (
  exists (select 1 from public.annonces a where a.id = annonce_id and (
    (a.statut = 'valide' and a.expires_at > now()) or a.user_id = auth.uid() or public.is_admin()))
);

drop policy if exists contacts_write on public.contacts;
create policy contacts_write on public.contacts for all to authenticated
  using (exists (select 1 from public.annonces a where a.id = annonce_id and (a.user_id = auth.uid() or public.is_admin())))
  with check (exists (select 1 from public.annonces a where a.id = annonce_id and (a.user_id = auth.uid() or public.is_admin())));

-- ---------- Accès par l'API du site ----------
-- Explicite, au cas où « Grant API access to new tables » n'était pas coché.
-- Sans danger : ce sont les règles ci-dessus (RLS) qui filtrent ce que chacun voit.
grant usage on schema public to anon, authenticated;
grant select on public.annonces to anon, authenticated;
grant insert, update, delete on public.annonces to authenticated;
grant select, insert, update, delete on public.contacts to authenticated;
grant execute on function public.is_admin() to anon, authenticated;

-- ---------- Après votre première connexion sur le site ----------
-- Remplacez l'adresse ci-dessous par la vôtre, puis exécutez ces deux lignes :
-- insert into public.admins (user_id)
--   select id from auth.users where email = 'votre.adresse@exemple.fr';
