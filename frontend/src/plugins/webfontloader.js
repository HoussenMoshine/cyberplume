/**
 * plugins/webfontloader.js
 *
 * webfontloader documentation: https://github.com/typekit/webfontloader
 */

export async function loadFonts () {
  const webFontLoader = await import('webfontloader')

  webFontLoader.load({
    google: {
      // Lato pour l'interface, Merriweather (titres + éditeur) ; italiques
      // inclus pour la prose (citations, résumés, texte en exergue).
      families: [
        'Lato:300,400,700,400italic&display=swap',
        'Merriweather:400,700,400italic&display=swap'
      ],
    },
  })
}
