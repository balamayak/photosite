const galleryGrid = document.getElementById('galleryGrid');
const modal = document.getElementById('photoModal');
const modalPhoto = document.getElementById('modalPhoto');
const prevButton = document.querySelector('.modal-nav.prev');
const nextButton = document.querySelector('.modal-nav.next');
let photoCards = [];
let currentIndex = 0;

function getPhotoUrl(item) {
  return item?.path || '';
}

function renderGallery(items) {
  if (!galleryGrid) return;
  galleryGrid.innerHTML = '';
  photoCards = items;

  items.forEach((item, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = `photo-card ${index % 3 === 0 ? 'tall' : ''} ${index === items.length - 1 ? 'wide' : ''}`.trim();
    button.style.backgroundImage = `url('${item.path}')`;
    button.setAttribute('data-image', item.path);
    button.setAttribute('data-index', String(index));
    button.setAttribute('aria-label', `Open ${item.original_name || 'photo'}`);
    button.addEventListener('click', () => openModal(index));
    galleryGrid.appendChild(button);
  });
}

function openModal(index) {
  currentIndex = index;
  if (!photoCards.length || !modal || !modalPhoto) return;

  modalPhoto.style.backgroundImage = `url("${getPhotoUrl(photoCards[currentIndex])}")`;
  modal.classList.add('open');
  modal.setAttribute('aria-hidden', 'false');
  document.body.style.overflow = 'hidden';
}

function closeModal() {
  if (!modal) return;
  modal.classList.remove('open');
  modal.setAttribute('aria-hidden', 'true');
  document.body.style.overflow = '';
}

function showAdjacent(step) {
  currentIndex = (currentIndex + step + photoCards.length) % photoCards.length;
  if (modalPhoto) {
    modalPhoto.style.backgroundImage = `url("${getPhotoUrl(photoCards[currentIndex])}")`;
  }
}

async function loadGallery() {
  try {
    const response = await fetch('/api/gallery');
    const data = await response.json();
    renderGallery(Array.isArray(data) ? data : []);
  } catch (error) {
    console.error('Failed to load gallery', error);
  }
}

prevButton?.addEventListener('click', () => showAdjacent(-1));
nextButton?.addEventListener('click', () => showAdjacent(1));

modal?.addEventListener('click', (event) => {
  if (event.target instanceof HTMLElement && event.target.dataset.close === 'true') {
    closeModal();
  }
});

document.addEventListener('keydown', (event) => {
  if (!modal?.classList.contains('open')) return;
  if (event.key === 'Escape') closeModal();
  if (event.key === 'ArrowLeft') showAdjacent(-1);
  if (event.key === 'ArrowRight') showAdjacent(1);
});

loadGallery();

document.querySelector('.contact-form')?.addEventListener('submit', (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('button');
  if (button) {
    const originalText = button.textContent;
    button.textContent = 'Thanks — I’ll be in touch';
    button.disabled = true;
    setTimeout(() => {
      button.textContent = originalText;
      button.disabled = false;
      event.currentTarget.reset();
    }, 1800);
  }
});
