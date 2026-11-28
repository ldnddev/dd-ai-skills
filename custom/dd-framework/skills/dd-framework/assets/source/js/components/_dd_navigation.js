// Swap Remix Icon classes on the icon glyph (<i>) inside a toggle button.
// Never put ri-* classes on the <button> itself: that would render a second glyph via ::before.
function dd_swap_icon(button, from_class, to_class) {
  const icon = button ? button.querySelector('i') : null;
  if (icon) {
    icon.classList.remove(from_class);
    icon.classList.add(to_class);
  }
}

function dd_toggle_icon(button, class_a, class_b) {
  const icon = button ? button.querySelector('i') : null;
  if (icon) {
    icon.classList.toggle(class_a);
    icon.classList.toggle(class_b);
  }
}

function dd_navigation() {

    const menu_toggle = document.querySelector('.dd-menu__toggle');
    const menu_close = document.querySelector('.dd-menu__close');
    const main_menu = document.querySelector('.navigation.-main-menu');

    if (menu_toggle) {
      menu_toggle.addEventListener('click', () => {
        // Swap the icon glyph inside the button
        dd_toggle_icon(menu_toggle, 'ri-menu-line', 'ri-close-line');
        // Toggle the -active class on the main menu div
        main_menu.classList.toggle('-active');
        // Force close search
        // Toggle the -active class on the search element
        dd_swap_icon(document.querySelector('.dd-search__toggle'), 'ri-close-line', 'ri-search-line');
        document.querySelector('.dd-search').classList.remove('-active');
      });
    }

    if (menu_close) {
      // Used if there is a close button as part of the menu when open on mobile
      menu_close.addEventListener('click', () => {
        // Swap the icon glyph inside the button
        dd_toggle_icon(menu_toggle, 'ri-close-line', 'ri-menu-line');
        // Toggle the -active class on the main menu div
        main_menu.classList.toggle('-active');
      });
    }

    // Add click event listeners to menu items with children
    const menuItemsWithChildren = document.querySelectorAll('.menu-item-has-children');
    menuItemsWithChildren.forEach(item => {
      item.addEventListener('click', (event) => {
        event.preventDefault();
        if (item.classList.contains('-active')) {
          // If already active, remove it
          item.classList.remove('-active');
          item.removeAttribute('aria-expanded');
        } else {
          // Remove -active class from all other menu items with children
          menuItemsWithChildren.forEach(otherItem => {
            otherItem.classList.remove('-active');
            otherItem.removeAttribute('aria-expanded');
          });
          // Add -active class to the clicked item
          item.classList.add('-active');
          item.setAttribute('aria-expanded', 'true');
        }
        // Set focus to the clicked item for keyboard navigation
        item.focus();
      });
    });

};

// Initialize on initial page load
document.addEventListener('DOMContentLoaded', () => {
  dd_navigation();
});
// Fire axe after HTMX settles
document.body.addEventListener("htmx:afterSettle", function (event) {
  dd_navigation();
});
