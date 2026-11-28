---
---
window.LAB_CONFIG = {
  supabaseUrl: {{ site.supabase.url | jsonify }},
  supabaseKey: {{ site.supabase.anon_key | jsonify }},
  baseurl: {{ site.baseurl | jsonify }},
  positions: {{ site.positions | jsonify }}
};
