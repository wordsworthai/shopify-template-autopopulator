if (window.__WWAIVideoPlayerInitialized__) {
  // Already initialized, skip
} else {
  class WWAIVideoPlayer extends HTMLElement {
    constructor() {
      super();
      this.desktopVideo = this.querySelector('.desktop_video_container video');
      this.mobileVideo = this.querySelector('.mobile_video_container video');
      this.playBtn = this.querySelector('.play-btn');
      this.muteBtn = this.querySelector('.mute-btn');
   
      this.desktopVideo?.addEventListener('click', () => this.togglePlayPause());
      this.mobileVideo?.addEventListener('click', () => this.togglePlayPause());
      this.playBtn?.addEventListener('click', () => this.togglePlayPause());
      this.muteBtn?.addEventListener('click', () => this.toggleMute());
    }
   
    getCurrentVideo() {
      const isIsolated = this.closest('.wwai-isolated-section');
      const isOnlyDesktop = this.classList.contains('wwai_only_desktop_video');
      const isDesktop = window.innerWidth >= 769;
   
      if (isIsolated) {
        return isOnlyDesktop ? this.desktopVideo : (isDesktop ? this.desktopVideo : this.mobileVideo);
      }
      return isDesktop ? this.desktopVideo : this.mobileVideo;
    }
   
    togglePlayPause() {
      const video = this.getCurrentVideo();
      if (!video) return;
   
      const player = video.closest('wwai-video-player');
      if (player !== this) {
        const otherVideo = player.getCurrentVideo();
        if (otherVideo && !otherVideo.paused) {
          otherVideo.pause();
          player.classList.remove('played');
        }
      }
   
      if (video.paused) {
        video.play();
        this.classList.add('played');
      } else {
        video.pause();
        this.classList.remove('played');
      }
   
      this.updateButtons();
    }
   
    toggleMute() {
      const video = this.getCurrentVideo();
      if (!video) return;
   
      video.muted = !video.muted;
      this.muteBtn.classList.toggle('active', video.muted);
      this.updateButtons();
    }
   
    updateButtons() {
      const video = this.getCurrentVideo();
      if (!video) return;
   
      const isPaused = video.paused;
      const isMuted = video.muted;
   
      if (this.playBtn) {
        this.playBtn.setAttribute('aria-label', isPaused ? 'Play video' : 'Pause video');
        const playText = this.playBtn.querySelector('.visually-hidden');
        if (playText) playText.textContent = isPaused ? 'Play video' : 'Pause video';
      }
   
      if (this.muteBtn) {
        this.muteBtn.setAttribute('aria-label', isMuted ? 'Unmute video' : 'Mute video');
        this.muteBtn.setAttribute('aria-pressed', isMuted.toString());
        const muteText = this.muteBtn.querySelector('.visually-hidden');
        if (muteText) muteText.textContent = isMuted ? 'Unmute video' : 'Mute video';
      }
   
      const status = this.querySelector('[aria-live="polite"]');
      if (status) {
        status.textContent = `Video is ${isPaused ? 'paused' : 'playing'} and ${isMuted ? 'muted' : 'unmuted'}`;
      }
    }
   
    connectedCallback() {
      window.addEventListener('resize', () => this.updateButtons());
    }
   }
   
   if (!customElements.get('wwai-video-player')) {
     customElements.define('wwai-video-player', WWAIVideoPlayer);
   }
   
   // Mark as initialized
   window.__WWAIVideoPlayerInitialized__ = true;
}