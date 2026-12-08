// Complete Identity invitations and recovery on the dedicated admin page.
if (/(?:invite_token|recovery_token|confirmation_token|access_token)=/.test(location.hash)) {
  const adminUrl = new URL('../admin/', document.currentScript.src);
  adminUrl.hash = location.hash;
  location.replace(adminUrl.href);
}
// Small native interactions for the static original-layout pages.
const header = document.querySelector('header.ext-header-wrapper');
for (const navigation of document.querySelectorAll('nav.wp-block-navigation')) {
const open = navigation.querySelector('.wp-block-navigation__responsive-container-open');
const close = navigation.querySelector('.wp-block-navigation__responsive-container-close');
const modal = navigation.querySelector('.wp-block-navigation__responsive-container');
if (!open || !modal) continue;
function closeMenu() {
  if (!modal) return;
  modal.classList.remove('is-menu-open', 'has-modal-open');
  modal.removeAttribute('aria-modal'); modal.removeAttribute('role');
  document.documentElement.classList.remove('has-modal-open');
  open?.setAttribute('aria-expanded', 'false');
}
open?.setAttribute('aria-expanded', 'false');
open?.setAttribute('aria-controls', modal?.id || 'modal-2');
open?.addEventListener('click', () => {
  modal.classList.add('is-menu-open', 'has-modal-open');
  modal.setAttribute('aria-modal', 'true'); modal.setAttribute('role', 'dialog');
  modal.setAttribute('aria-label', 'Menü');
  document.documentElement.classList.add('has-modal-open');
  open.setAttribute('aria-expanded', 'true');close?.focus();
});
close?.addEventListener('click', () => {closeMenu();open?.focus();});
modal?.addEventListener('click', event => {if(event.target.closest('a'))closeMenu();});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && modal?.classList.contains('is-menu-open')) {closeMenu();open?.focus();}
  if (event.key === 'Tab' && modal?.classList.contains('is-menu-open')) {
    const items=[...modal.querySelectorAll('a[href],button')].filter(e=>e.getClientRects().length);
    const first=items[0],last=items.at(-1);
    if(event.shiftKey && document.activeElement===first){event.preventDefault();last.focus();}
    if(!event.shiftKey && document.activeElement===last){event.preventDefault();first.focus();}
  }
});
}
if(header){new ResizeObserver(entries=>{
  const height=entries[0].target.getBoundingClientRect().height;
  document.documentElement.style.setProperty('--ext-header-height',height+'px');
  document.body.style.setProperty('--header',height+'px');
}).observe(header);}
if(header){
  const updateHeader=()=>header.classList.toggle('is-scrolled',window.scrollY>12);
  window.addEventListener('scroll',updateHeader,{passive:true});updateHeader();
}
for (const button of document.querySelectorAll('.wp-block-accordion-heading__toggle')) {
  const panel=document.getElementById(button.getAttribute('aria-controls'));
  if(!panel)continue;
  button.setAttribute('aria-expanded','false');panel.hidden=true;
  button.addEventListener('click',()=>{
    const expanded=button.getAttribute('aria-expanded')!=='true';
    button.setAttribute('aria-expanded',String(expanded));panel.hidden=!expanded;
    button.closest('.wp-block-accordion-item')?.classList.toggle('is-open',expanded);
    const icon=button.querySelector('.wp-block-accordion-heading__toggle-icon');if(icon)icon.textContent=expanded?'−':'+';
  });
}
for(const trigger of document.querySelectorAll('.lightbox-trigger')){
  trigger.addEventListener('click',()=>{
    const image=trigger.closest('figure')?.querySelector('img');if(!image)return;
    const dialog=document.createElement('dialog');dialog.className='original-lightbox';
    const closeButton=document.createElement('button');closeButton.textContent='Schliessen';closeButton.setAttribute('aria-label','Bild schliessen');
    const full=image.cloneNode();full.removeAttribute('width');full.removeAttribute('height');
    dialog.append(closeButton,full);document.body.append(dialog);dialog.showModal();
    const dismiss=()=>{dialog.close();dialog.remove();trigger.focus();};
    closeButton.addEventListener('click',dismiss);dialog.addEventListener('click',e=>{if(e.target===dialog)dismiss();});
    dialog.addEventListener('cancel',e=>{e.preventDefault();dismiss();});
  });
}
