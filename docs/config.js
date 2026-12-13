// Connexion à la base d'annonces (Supabase → Project Settings → API).
// La clé « anon / publishable » est faite pour être publique : ce sont les règles
// d'accès de la base (supabase/schema.sql) qui protègent les données.
// Tant que ces deux valeurs sont vides, le site fonctionne sans les annonces.
window.GUICHET = {
  supabaseUrl: "https://ekaznkfywhjllwwnhxjk.supabase.co",
  supabaseKey: "sb_publishable_rMGO6VJ0ag13MfORCF4qqw_gYhqjPmR"
};
