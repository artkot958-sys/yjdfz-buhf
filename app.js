(() => {
  const menuButton = document.querySelector('.menu-toggle');
  const navigation = document.querySelector('.main-nav');

  menuButton?.addEventListener('click', () => {
    const isOpen = menuButton.getAttribute('aria-expanded') === 'true';
    menuButton.setAttribute('aria-expanded', String(!isOpen));
    menuButton.setAttribute('aria-label', isOpen ? 'Открыть меню' : 'Закрыть меню');
    navigation?.classList.toggle('is-open', !isOpen);
  });

  navigation?.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      menuButton?.setAttribute('aria-expanded', 'false');
      menuButton?.setAttribute('aria-label', 'Открыть меню');
      navigation.classList.remove('is-open');
    });
  });

  const stateButtons = [...document.querySelectorAll('.state-button')];
  const avatar = document.querySelector('.avatar-image');
  const stage = document.querySelector('.chroma-stage');
  const livePill = document.querySelector('.live-pill');
  const states = {
    idle: { src: 'assets/gray_cat_idle.png', alt: 'Серый кот PNGТубера: обычный кадр', label: 'ГОТОВ' },
    talk: { src: 'assets/gray_cat_talk.png', alt: 'Серый кот PNGТубера говорит', label: 'ГОВОРИТ' },
    blink: { src: 'assets/gray_cat_blink.png', alt: 'Серый кот PNGТубера моргает', label: 'МОРГНУЛ' },
  };
  let selectedIndex = 0;
  let manualUntil = 0;
  const stateNames = ['idle', 'talk', 'blink'];

  function showState(name, index = stateNames.indexOf(name)) {
    const state = states[name];
    if (!state || !avatar) return;
    selectedIndex = index;
    avatar.src = state.src;
    avatar.alt = state.alt;
    livePill.lastChild.textContent = ` ${state.label}`;
    stage?.classList.toggle('is-talking', name === 'talk');
    stage?.classList.toggle('is-blinking', name === 'blink');
    stateButtons.forEach((button) => {
      const active = button.dataset.state === name;
      button.classList.toggle('is-active', active);
      button.setAttribute('aria-pressed', String(active));
    });
  }

  stateButtons.forEach((button) => {
    button.addEventListener('click', () => {
      showState(button.dataset.state);
      manualUntil = Date.now() + 7000;
    });
  });

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reducedMotion) {
    window.setInterval(() => {
      if (Date.now() < manualUntil || document.hidden) return;
      selectedIndex = (selectedIndex + 1) % stateNames.length;
      showState(stateNames[selectedIndex], selectedIndex);
    }, 2800);
  }
})();
