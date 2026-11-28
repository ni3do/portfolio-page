# Mockups

Design mockups for the homepage redesign. Not part of the current site's build.

Open `index.html`: the first visit picks one of three designs at random and remembers it;
the switcher in the bottom-right corner moves between them.

| Skin | Folder | Idea |
|---|---|---|
| Neovim | `nvim-solar/` | The homepage as a Neovim window (Catppuccin Macchiato, JetBrains Mono). Orbit diagram left, the project's README with a real repo snippet right. |
| Comic | `comic-solar/` | Hand-inked solar system: Simon as the sun, each project an illustrated planet, card + full index. |
| 3D | `3d-solar/` | three.js solar system with a live sun shader, textured planets, bloom, labels, a fly-to card and a tour. |

All three read the same content from `shared/projects.js`. Distance from the sun = how recently
the repo was pushed (`orbitOf`); push dates are frozen at 2026-11-28 for the mockup. On the real
site a scheduled job would refresh `last` from GitHub.

`3d-solar/t3.js` is three.js 0.159 plus GLTFLoader, OrbitControls and the bloom passes, bundled
with esbuild into one script.
