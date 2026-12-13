-- Alerte e-mail au modérateur à chaque annonce à valider (envoi par l'API Brevo).
-- À exécuter une fois dans Supabase : SQL Editor → New query → Run.
-- Prérequis : la clé API Brevo enregistrée dans le coffre (voir l'étape 1 du guide,
-- requête à part : select vault.create_secret('xkeysib-…', 'brevo_api_key');).

create extension if not exists pg_net with schema extensions;

create or replace function public.notifier_moderateur() returns trigger
language plpgsql security definer set search_path = public, extensions as $$
declare
  cle   text;
  dest  text := 'math.le.vaillant@gmail.com';             -- adresse du modérateur
  site  text := 'https://mathlevaillant-creator.github.io/guichet-reemploi/';
  quoi  text;
  h     text;
begin
  select decrypted_secret into cle from vault.decrypted_secrets where name = 'brevo_api_key' limit 1;
  if cle is null then
    return new;                                            -- pas de clé : on n'envoie rien, sans bloquer
  end if;
  quoi := case when new.type = 'offre' then 'Propose' else 'Cherche' end;
  h := '<p><b>' || quoi || '</b> : ' || replace(replace(new.titre, '<', '&lt;'), '>', '&gt;') || '</p>'
    || '<p>' || replace(replace(coalesce(new.famille, ''), '<', '&lt;'), '>', '&gt;')
    || ' · ' || replace(replace(coalesce(new.commune, ''), '<', '&lt;'), '>', '&gt;')
    || coalesce(' · ' || replace(replace(new.quantite, '<', '&lt;'), '>', '&gt;'), '') || '</p>'
    || case when tg_op = 'UPDATE' then '<p>Annonce modifiée par son auteur après validation.</p>' else '' end
    || '<p><a href="' || site || 'admin.html">Ouvrir la modération</a></p>';
  perform net.http_post(
    url     := 'https://api.brevo.com/v3/smtp/email',
    headers := jsonb_build_object('api-key', cle, 'Content-Type', 'application/json', 'accept', 'application/json'),
    body    := jsonb_build_object(
      'sender', jsonb_build_object('name', 'Guichet réemploi', 'email', dest),
      'to', jsonb_build_array(jsonb_build_object('email', dest)),
      'subject', 'À valider – ' || quoi || ' : ' || left(new.titre, 80),
      'htmlContent', h)
  );
  return new;
exception when others then
  return new;                                              -- une alerte ratée ne bloque jamais l'annonce
end $$;

drop trigger if exists notifier_nouvelle on public.annonces;
create trigger notifier_nouvelle after insert on public.annonces
  for each row execute function public.notifier_moderateur();

drop trigger if exists notifier_modifiee on public.annonces;
create trigger notifier_modifiee after update on public.annonces
  for each row when (old.statut = 'valide' and new.statut = 'en_attente')
  execute function public.notifier_moderateur();
