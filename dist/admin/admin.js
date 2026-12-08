(() => {
  const $ = id => document.getElementById(id);
  let started = false, loginBusy = false;
  function status(text, error=false) { $('status').textContent=text;$('status').classList.toggle('error',error); }
  function showSetup() { $('setup').hidden=false;$('login-actions').hidden=true;status('Netlify Identity ist für diese Website noch nicht aktiviert.',true); }
  function loadScript(src) {return new Promise((resolve,reject)=>{const s=document.createElement('script');s.src=src;s.onload=resolve;s.onerror=()=>reject(new Error('Der Editor konnte nicht geladen werden.'));document.head.append(s);});}
  async function enter(user) {
    if(!user||started||loginBusy)return;
    const roles=user.app_metadata?.roles||[];
    if(!roles.includes('admin')) {
      status('Du bist angemeldet. Für den Editor benötigt dein Identity-Benutzer die Rolle «admin». Bitte die Rolle in Netlify vergeben und danach neu anmelden.',true);
      $('login-actions').hidden=false;$('login').hidden=true;$('logout').hidden=false;return;
    }
    loginBusy=true;status('Anmeldung erfolgreich. Repository-Zugriff wird geprüft …');
    try {
      const token=await user.jwt();
      const gateway=await fetch('/.netlify/git/settings',{headers:{Authorization:'Bearer '+token,Accept:'application/json'},cache:'no-store'});
      if(!gateway.ok){$('gateway-help').hidden=false;$('logout').hidden=false;$('login-actions').hidden=false;throw new Error('Die Anmeldung funktioniert, aber Git Gateway ist noch nicht bereit.');}
      const response=await fetch('config.yml',{cache:'no-store'});if(!response.ok)throw new Error('Die Editor-Konfiguration fehlt.');
      const config=await response.json();config.load_config_file=false;
      status('Editor wird geladen …');await loadScript('../assets/vendor/decap-cms.js');
      window.CMS.init({config});started=true;$('admin-shell').hidden=true;
    } catch(error) { status(error.message,true); }
    finally{loginBusy=false;}
  }
  async function boot() {
    try {
      const response=await fetch('/.netlify/identity/settings',{cache:'no-store',headers:{Accept:'application/json'}});
      if(!response.ok){showSetup();return;}
      const type=response.headers.get('content-type')||'';if(!type.includes('json')){showSetup();return;}
      if(!window.netlifyIdentity)throw new Error('Die Anmeldekomponente konnte nicht geladen werden. Bitte die Seite neu laden.');
      $('setup').hidden=true;$('login-actions').hidden=false;status('Melde dich mit deinem Identity-Benutzer dieser Website an.');
      netlifyIdentity.on('init',user=>{if(user)enter(user);});
      netlifyIdentity.on('login',user=>{netlifyIdentity.close();enter(user);});
      netlifyIdentity.on('logout',()=>location.reload());
      netlifyIdentity.on('error',()=>status('Die Anmeldung konnte nicht abgeschlossen werden. Bitte erneut versuchen.',true));
      $('login').addEventListener('click',()=>netlifyIdentity.open('login'));
      $('logout').addEventListener('click',()=>netlifyIdentity.logout());
      netlifyIdentity.init();
      const user=netlifyIdentity.currentUser();if(user)enter(user);
    } catch(error){status(error.message,true);}
  }
  $('retry').addEventListener('click',()=>location.reload());boot();
})();
