(() => {
  const by = id => document.getElementById(id);
  const tracks = JSON.parse(by('narration-data').textContent);
  const audio = by('narrator');
  const captions = by('narration-caption');
  const fullscreenCaption = by('presentation-caption');
  const status = by('narration-status');
  const play = by('watch-auto');
  const one = by('watch-slide');
  const speed = by('narration-speed');
  const subs = by('narration-subs');
  const resume = by('resume-lesson');
  const LAB_INTRO = 30, LAB_END = 42, EXPLANATION = 43;
  let page = 0;
  let sequence = false;
  let subtitles = true;
  let blocked = false;
  let loadVersion = 0;
  const lab = p => p >= LAB_INTRO && p <= LAB_END;
  const number = n => String(n).padStart(2, '0');

  function setControls() {
    resume.hidden = !lab(page);
    play.setAttribute('aria-pressed', String(sequence));
    play.textContent = sequence ? '연속 재생 끄기' : '연속 재생';
  }
  function caption() {
    const time = audio.currentTime;
    const cue = tracks[page - 1]?.cues?.find(c => time >= c.start && time < c.end);
    const text = subtitles ? cue?.text || '' : '';
    captions.textContent = text;
    fullscreenCaption.textContent = text;
  }
  async function listen({restart = false} = {}) {
    if (!audio.getAttribute('src')) return;
    if (restart || audio.ended) audio.currentTime = 0;
    blocked = false;
    const version = loadVersion;
    try {
      await audio.play();
      if (version === loadVersion) status.textContent = `${page}쪽 · 합성 내레이션 재생 중`;
    } catch {
      if (version === loadVersion) {
        blocked = true;
        status.textContent = '재생 버튼을 눌러 음성을 계속 들을 수 있습니다.';
      }
    }
  }
  function load(n) {
    if (n === page) return;
    loadVersion++;
    audio.pause();
    page = n;
    if (n > LAB_INTRO && n <= LAB_END) sequence = false;
    setControls();
    audio.removeAttribute('src');
    audio.replaceChildren();
    const data = tracks[n - 1];
    captions.textContent = '';
    fullscreenCaption.textContent = '';
    const label = n === LAB_INTRO ? '실습 안내가 끝나면 자동 재생이 멈춥니다.'
      : lab(n) ? '실습 장표 음성은 필요한 안내만 골라 들을 수 있습니다.'
      : '재생을 누르면 현재 장표의 음성을 들을 수 있습니다.';
    status.textContent = label;
    if (!data?.cues?.length) {
      status.textContent = '이 장표의 음성 파일이 아직 준비되지 않았습니다.';
      return;
    }
    audio.src = 'audio/' + number(n) + '.mp3';
    if (location.protocol !== 'file:') {
      const track = document.createElement('track');
      Object.assign(track, {kind:'captions', srclang:'ko', label:'한국어', src:'audio/' + number(n) + '.vtt'});
      audio.append(track);
    }
    audio.playbackRate = Number(speed.value);
    if (sequence) listen();
  }

  audio.addEventListener('loadedmetadata', () => { audio.playbackRate = Number(speed.value); });
  audio.addEventListener('timeupdate', caption);
  audio.addEventListener('seeked', caption);
  audio.addEventListener('keydown', event => event.stopPropagation());
  audio.addEventListener('ended', () => {
    caption();
    if (page === LAB_INTRO || (sequence && page === tracks.length)) {
      sequence = false;
      setControls();
      status.textContent = page === LAB_INTRO ? '자율 실습 구간입니다. 준비되면 해설 이어 보기를 누르세요.' : '강의 재생을 마쳤습니다.';
    } else if (sequence && page < tracks.length && !lab(page)) {
      window.courseDeck.show(page);
    } else {
      status.textContent = `${page}쪽 음성 완료`;
    }
  });
  audio.addEventListener('error', () => {
    if (!audio.getAttribute('src')) return;
    sequence = false;
    setControls();
    status.textContent = '이 장표의 음성을 불러오지 못했습니다. 다시 재생하거나 다음 페이지로 이동할 수 있습니다.';
  });
  play.addEventListener('click', () => {
    if (lab(page) && page !== LAB_INTRO) {
      sequence = false;
      setControls();
      status.textContent = '실습 중에는 장표별로 음성을 재생하세요. 해설 이어 보기로 연속 재생을 시작할 수 있습니다.';
      return;
    }
    if (blocked) {
      listen();
      return;
    }
    sequence = !sequence;
    setControls();
    if (sequence) listen();
    else status.textContent = '연속 재생을 끄고 현재 장표에 머뭅니다.';
  });
  one.addEventListener('click', () => {
    sequence = false;
    setControls();
    listen({restart:true});
  });
  resume.addEventListener('click', () => {
    sequence = true;
    window.courseDeck.show(EXPLANATION - 1);
  });
  speed.addEventListener('change', () => { audio.playbackRate = Number(speed.value); });
  subs.addEventListener('click', () => {
    subtitles = !subtitles;
    subs.setAttribute('aria-pressed', String(subtitles));
    subs.textContent = subtitles ? '자막 켜짐' : '자막 꺼짐';
    caption();
  });
  window.addEventListener('course-slide', e => load(e.detail.page));
  load(Number(document.querySelector('.slide.active').id.replace('slide-', '')));
})();
