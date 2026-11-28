// Skin switcher: a small fixed control on every skin. The entry page picks a random
// skin on first visit; choosing one here remembers it (per browser, best effort).
(() => {
  const SKINS = [['nvim', 'nvim-solar', 'Neovim'], ['comic', 'comic-solar', 'Comic'], ['3d', '3d-solar', '3D']];
  const here = document.documentElement.dataset.skin;
  const box = document.createElement('nav');
  box.setAttribute('aria-label', 'Switch design');
  box.style.cssText = 'position:fixed;right:14px;bottom:14px;z-index:50;display:flex;gap:4px;align-items:center;padding:4px;border-radius:999px;background:rgba(24,25,38,.86);border:1px solid rgba(202,211,245,.18);font:500 13px/1 Inter,system-ui,sans-serif;backdrop-filter:blur(8px)';
  const lab = document.createElement('span'); lab.textContent = 'design'; lab.style.cssText = 'color:#a5adcb;padding:0 8px 0 10px'; box.appendChild(lab);
  SKINS.forEach(([key, dir, name]) => {
    const a = document.createElement('a'); a.href = '../' + dir + '/index.html'; a.textContent = name;
    const on = key === here;
    a.style.cssText = 'display:inline-flex;align-items:center;min-height:36px;padding:0 12px;border-radius:999px;text-decoration:none;' + (on ? 'background:#cad3f5;color:#181926' : 'color:#cad3f5');
    if (on) a.setAttribute('aria-current', 'page');
    a.addEventListener('click', () => { try { localStorage.setItem('homepage-skin', key); } catch (e) {} });
    box.appendChild(a);
  });
  document.body.appendChild(box);
})();
