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

  const latestRelease = document.querySelector('#latest-release');
  const archive = document.querySelector('#release-archive');
  const releaseDate = (value) => {
    const date = new Date(`${value}T00:00:00`);
    return Number.isNaN(date.getTime())
      ? value
      : new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' }).format(date);
  };

  function makeTextElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.textContent = text;
    return element;
  }

  function downloadLink(release, className, label, urlField = 'download_url') {
    const link = document.createElement('a');
    link.className = className;
    link.href = release[urlField];
    link.target = '_blank';
    link.rel = 'noopener';
    link.append(document.createTextNode(label));
    const arrow = document.createElement('span');
    arrow.setAttribute('aria-hidden', 'true');
    arrow.textContent = ' ↓';
    link.append(arrow);
    return link;
  }

  function renderLatestRelease(release) {
    document.querySelector('#latest-release-version').textContent = `PNGТубер ${release.version}`;
    document.querySelector('#latest-release-title').textContent = release.title;
    document.querySelector('#latest-release-summary').textContent = release.summary;
    document.querySelector('#latest-release-date').textContent = releaseDate(release.date);
    document.querySelector('#latest-release-date').dateTime = release.date;
    const list = document.querySelector('#latest-release-changes');
    list.replaceChildren();
    release.changes.forEach((change) => list.append(makeTextElement('li', '', change)));
    const download = document.querySelector('#latest-release-download');
    download.href = release.download_url;
    const androidDownload = document.querySelector('#latest-android-download');
    androidDownload.href = release.android_download_url;
    document.querySelector('#android-download-button').href = release.android_download_url;
    const androidUpdate = release.android_update;
    document.querySelector('#android-release-version').textContent = release.version;
    document.querySelector('#android-release-title').textContent = androidUpdate.title;
    document.querySelector('#android-release-summary').textContent = androidUpdate.summary;
    const androidChanges = document.querySelector('#android-release-changes');
    androidChanges.replaceChildren();
    androidUpdate.changes.forEach((change) => androidChanges.append(makeTextElement('li', '', change)));
    document.querySelector('#android-release-link').href = release.android_download_url;
  }

  function renderArchive(releases, latestVersion) {
    archive.replaceChildren();
    const previousReleases = releases.filter((release) => release.version !== latestVersion);
    const count = previousReleases.length;
    const countWord = count % 10 === 1 && count % 100 !== 11
      ? 'версия'
      : count % 10 >= 2 && count % 10 <= 4 && (count % 100 < 12 || count % 100 > 14)
        ? 'версии'
        : 'версий';
    document.querySelector('#archive-count').textContent = `${count} ${countWord}`;
    if (!count) {
      archive.append(makeTextElement('p', 'archive-loading', 'Предыдущих выпусков пока нет. После следующих обновлений установщики появятся здесь.'));
      return;
    }
    previousReleases.forEach((release) => {
      const card = document.createElement('article');
      card.className = 'archive-card';
      const info = document.createElement('div');
      info.className = 'archive-info';
      const eyebrow = makeTextElement('span', 'archive-version', `Версия ${release.version}`);
      const heading = makeTextElement('h4', '', release.title);
      const summary = makeTextElement('p', 'archive-summary', release.summary);
      const date = makeTextElement('time', 'archive-date', releaseDate(release.date));
      date.dateTime = release.date;
      info.append(eyebrow, heading, summary, date);
      const downloads = document.createElement('div');
      downloads.className = 'archive-downloads';
      downloads.append(
        downloadLink(release, 'archive-download', 'Windows'),
        downloadLink(release, 'archive-download archive-download-android', 'Android APK', 'android_download_url'),
      );
      card.append(info, downloads);
      archive.append(card);
    });
  }

  async function loadReleaseHistory() {
    if (!latestRelease || !archive) return;
    try {
      const response = await fetch(`versions.json?v=${Date.now()}`, { cache: 'no-store' });
      if (!response.ok) throw new Error('Не удалось загрузить список версий.');
      const catalog = await response.json();
      if (!Array.isArray(catalog.releases) || !catalog.releases.length) throw new Error('Список выпусков пока пуст.');
      const releases = catalog.releases.filter((release) => {
        const url = new URL(release.download_url);
        const androidUrl = new URL(release.android_download_url);
        const isReleaseAsset = (assetUrl) => assetUrl.protocol === 'https:'
          && assetUrl.hostname === 'github.com'
          && assetUrl.pathname.startsWith('/artkot958-sys/yjdfz-buhf/releases/download/');
        return /^\d+\.\d+\.\d+$/.test(release.version)
          && release.title && release.summary && Array.isArray(release.changes)
          && release.android_update && release.android_update.title && release.android_update.summary
          && Array.isArray(release.android_update.changes)
          && /^\d{4}-\d{2}-\d{2}$/.test(release.date)
          && isReleaseAsset(url) && isReleaseAsset(androidUrl);
      });
      const latest = releases.find((release) => release.version === catalog.latest_version);
      if (!latest) throw new Error('Не найдена информация о последней версии.');
      renderLatestRelease(latest);
      renderArchive(releases, catalog.latest_version);
    } catch (error) {
      document.querySelector('#latest-release-title').textContent = 'Не удалось загрузить список версий';
      document.querySelector('#latest-release-summary').textContent = 'Попробуй обновить страницу или открой загрузки на GitHub.';
      archive.replaceChildren(makeTextElement('p', 'archive-loading', 'Архив версий временно недоступен.'));
    }
  }

  loadReleaseHistory();
})();
