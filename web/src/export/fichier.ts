/** Remet un fichier à la personne, sur son action ; rien ne quitte le navigateur. */
export function telecharger(contenu: Blob, nom: string) {
  const adresse = URL.createObjectURL(contenu)
  const lien = document.createElement('a')
  lien.href = adresse
  lien.download = nom
  lien.click()
  // Le navigateur lit l'adresse après le clic : la libérer aussitôt annulerait le téléchargement.
  setTimeout(() => URL.revokeObjectURL(adresse), 10_000)
}
