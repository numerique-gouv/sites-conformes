document.addEventListener('DOMContentLoaded', () => {
  const setupSeeMoreButton = (buttonId, subpageClass) => {
    const button = document.getElementById(buttonId);
    if (button) {
      button.addEventListener('click', () => {
        const hiddenSubpages = document.querySelectorAll(`.${subpageClass}.hidden`);
        hiddenSubpages.forEach(subpage => {
          subpage.classList.remove('hidden');
        });
        const firstLink = hiddenSubpages[0].querySelector('a');
        if (firstLink) {
          firstLink.focus();
        }
        button.setAttribute('aria-expanded', 'true');
        button.style.display = 'none';
      });
    }
  };

  setupSeeMoreButton('see-more-citizens', 'citizen-subpage');
  setupSeeMoreButton('see-more-companies', 'company-subpage');
  setupSeeMoreButton('see-more-agents', 'agent-subpage');
  setupSeeMoreButton('see-more-expertises', 'expertise-subpage');
  setupSeeMoreButton('see-more-documents', 'document-subpage');
  setupSeeMoreButton('see-more-financements', 'financement-subpage');
  setupSeeMoreButton('see-more-outils', 'outil-subpage');
  setupSeeMoreButton('see-more-pilotages', 'pilotage-subpage');
});
