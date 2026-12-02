import { act, fireEvent, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { setAccessToken } from '../api/client';
import type { User } from '../api/auth';
import { copyStateQueryKey, type PublicTemplate } from '../api/marketplace';
import { aliceRoom } from '../test/fixtures/rooms';
import { renderWithQueryClient } from '../test/renderWithQueryClient';
import {
  alice,
  type BackendMock,
  errorResponse,
  stubBackend,
  tokenResponse,
} from '../test/stubBackend';
import { LoginPage } from './LoginPage';
import { PublicTemplatePage } from './PublicTemplatePage';

const templateId: string = '5d0c2a8e-1f3b-4c7a-9e21-3a4b5c6d7e01';
const templateRoute: string = `GET /marketplace/templates/${templateId}`;

const chips: PublicTemplate = {
  id: templateId,
  name: 'Chips',
  owner_name: 'Camille',
  featured: false,
  tags: ['apéro', 'snacks'],
  like_count: 12,
  copy_allowed: false,
  lineage: [],
  tiers: [
    { id: 'tier-s', name: 'S', color: '#FF3B6B', position: 0 },
    { id: 'tier-a', name: 'A', color: '#FF8A2A', position: 1 },
  ],
  tiles: [
    { id: 'tile-paprika', text: 'Paprika', image_url: null, image_removed: false },
    {
      id: 'tile-photo',
      text: null,
      image_url: 'https://images.example.com/photo.webp',
      image_removed: false,
    },
    { id: 'tile-removed', text: 'Nature', image_url: null, image_removed: true },
  ],
};

function renderPage(path: string = `/marketplace/templates/${templateId}`, currentUser?: User) {
  return renderWithQueryClient(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/marketplace/templates/:templateId" element={<PublicTemplatePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/r/:code" element={<h1>Lobby</h1>} />
        <Route path="/templates/:templateId" element={<h1>Éditeur</h1>} />
      </Routes>
    </MemoryRouter>,
    { currentUser },
  );
}

describe('PublicTemplatePage', () => {
  afterEach(() => {
    setAccessToken(null);
    vi.unstubAllGlobals();
  });

  it('shows a public template to a visitor: owner, tags, tiers and items', async () => {
    stubBackend({ [templateRoute]: () => Response.json(chips) });

    renderPage();

    expect(await screen.findByRole('heading', { level: 1, name: 'Chips' })).toBeInTheDocument();
    expect(screen.getByText('par Camille')).toBeInTheDocument();
    expect(document.title).toBe('Chips · TierList');
    const tags: HTMLElement = screen.getByRole('list', { name: 'Étiquettes du modèle' });
    expect(
      within(tags)
        .getAllByRole('listitem')
        .map((tag) => tag.textContent),
    ).toEqual(['apéro', 'snacks']);
    expect(screen.getByText('S')).toBeInTheDocument();
    expect(screen.getByText('A')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Éléments (3)' })).toBeInTheDocument();
    expect(screen.getByText('Paprika')).toBeInTheDocument();
    expect(screen.getByRole('img', { name: "Image de l'élément 2" })).toHaveAttribute(
      'src',
      'https://images.example.com/photo.webp',
    );
    expect(screen.getByText('Nature')).toBeInTheDocument();
  });

  it('links back to the public templates and from each tag to its search', async () => {
    stubBackend({ [templateRoute]: () => Response.json(chips) });

    renderPage();

    expect(await screen.findByRole('link', { name: 'Modèles publics' })).toHaveAttribute(
      'href',
      '/marketplace',
    );
    expect(await screen.findByRole('link', { name: 'apéro' })).toHaveAttribute(
      'href',
      '/marketplace?tag=ap%C3%A9ro',
    );
  });

  it('shows an official template in the picks signed by TierList with its badge', async () => {
    stubBackend({
      [templateRoute]: () => Response.json({ ...chips, owner_name: 'TierList', featured: true }),
    });

    renderPage();

    expect(await screen.findByText('par TierList')).toBeInTheDocument();
    expect(screen.getByText('Sélection TierList')).toBeInTheDocument();
  });

  it('says that a template without items has none', async () => {
    stubBackend({ [templateRoute]: () => Response.json({ ...chips, tiles: [] }) });

    renderPage();

    expect(
      await screen.findByText("Ce modèle n'a aucun élément pour l'instant."),
    ).toBeInTheDocument();
  });

  it('says that a template is not available without saying why', async () => {
    stubBackend({ [templateRoute]: () => errorResponse(404, 'template_not_found') });

    renderPage();

    expect(await screen.findByText("Ce modèle n'est pas disponible.")).toBeInTheDocument();
    expect(screen.getByRole('link', { name: "Retour à l'accueil" })).toHaveAttribute('href', '/');
    expect(document.title).toBe('Modèle indisponible · TierList');
  });

  it('says that a link that is not a template id is not available, without asking', () => {
    const fetchMock: BackendMock = stubBackend({});

    renderPage('/marketplace/templates/not-an-id');

    expect(screen.getByText("Ce modèle n'est pas disponible.")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('shows why the template cannot be read', async () => {
    stubBackend({ [templateRoute]: () => errorResponse(500, 'internal_error') });

    renderPage();

    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByText("Ce modèle n'est pas disponible.")).not.toBeInTheDocument();
  });

  it('lets a visitor report the template', async () => {
    const fetchMock: BackendMock = stubBackend({
      [templateRoute]: () => Response.json(chips),
      'POST /reports': () => Response.json({ id: 'report-id' }, { status: 201 }),
    });
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: 'Signaler : Chips' }));
    const dialog: HTMLElement = screen.getByRole('dialog', { name: 'Signaler ce modèle' });
    fireEvent.click(within(dialog).getByRole('radio', { name: 'Spam' }));
    fireEvent.click(within(dialog).getByRole('button', { name: 'Envoyer le signalement' }));

    const request: Request = await waitFor(() => {
      const call = fetchMock.mock.calls.find(([sent]) => sent.url.endsWith('/reports'));
      if (call === undefined) throw new Error('No report sent yet');
      return call[0];
    });
    await expect(request.clone().json()).resolves.toMatchObject({
      target_kind: 'template',
      target_id: templateId,
      reason: 'spam',
    });
  });

  it('lets a signed-in user create a room with the template', async () => {
    const fetchMock: BackendMock = stubBackend({
      [templateRoute]: () => Response.json(chips),
      'POST /rooms': () => Response.json(aliceRoom, { status: 201 }),
    });
    renderPage(undefined, alice);

    fireEvent.click(await screen.findByRole('button', { name: 'Créer une salle avec Chips' }));

    expect(await screen.findByRole('heading', { name: 'Lobby' })).toBeInTheDocument();
    const call = fetchMock.mock.calls.find(([sent]) => sent.url.endsWith('/rooms'));
    await expect(call?.[0].clone().json()).resolves.toEqual({ template_id: templateId });
  });

  it('says why the room cannot be created', async () => {
    stubBackend({
      [templateRoute]: () => Response.json(chips),
      'POST /rooms': () => errorResponse(404, 'template_not_found'),
    });
    renderPage(undefined, alice);

    fireEvent.click(await screen.findByRole('button', { name: 'Créer une salle avec Chips' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Ce modèle est introuvable.');
  });

  it('asks a visitor to sign in to play, then brings them back to the template', async () => {
    stubBackend({
      [templateRoute]: () => Response.json(chips),
      'POST /auth/login': tokenResponse('login-token'),
      'GET /auth/me': () => Response.json(alice),
    });
    renderPage();

    fireEvent.click(await screen.findByRole('link', { name: 'Se connecter pour jouer' }));
    expect(screen.getByRole('link', { name: 'Continuer avec Google' })).toHaveAttribute(
      'href',
      `/api/auth/google/login?return_to=%2Fmarketplace%2Ftemplates%2F${templateId}`,
    );
    fireEvent.change(screen.getByLabelText('E-mail'), { target: { value: 'alice@example.com' } });
    fireEvent.change(screen.getByLabelText('Mot de passe'), {
      target: { value: 'correct horse battery staple' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Se connecter' }));

    expect(
      await screen.findByRole('button', { name: 'Créer une salle avec Chips' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 1, name: 'Chips' })).toBeInTheDocument();
  });

  describe('likes', () => {
    const likeRoute: string = `/marketplace/templates/${templateId}/like`;

    function likeState(liked: boolean, likeCount: number, canLike: boolean = true): Response {
      return Response.json({ liked, like_count: likeCount, can_like: canLike });
    }

    it('lets a signed-in user like the template, then remove their like', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(chips),
        [`GET ${likeRoute}`]: () => likeState(false, 12),
        [`PUT ${likeRoute}`]: () => likeState(true, 13),
        [`DELETE ${likeRoute}`]: () => likeState(false, 12),
      });
      renderPage(undefined, alice);

      const button: HTMLElement = await screen.findByRole('button', { name: "J'aime · 12" });
      expect(button).toHaveAttribute('aria-pressed', 'false');
      fireEvent.click(button);

      const liked: HTMLElement = await screen.findByRole('button', { name: "J'aime · 13" });
      expect(liked).toHaveAttribute('aria-pressed', 'true');
      fireEvent.click(liked);

      expect(await screen.findByRole('button', { name: "J'aime · 12" })).toHaveAttribute(
        'aria-pressed',
        'false',
      );
    });

    it('says why an account without a confirmed email cannot like', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(chips),
        [`GET ${likeRoute}`]: () => likeState(false, 12),
        [`PUT ${likeRoute}`]: () => errorResponse(403, 'email_not_verified'),
      });
      renderPage(undefined, alice);

      fireEvent.click(await screen.findByRole('button', { name: "J'aime · 12" }));

      expect(await screen.findByRole('alert')).toHaveTextContent(/e-mail/i);
    });

    it('shows the owner the number of likes without a button', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(chips),
        [`GET ${likeRoute}`]: () => likeState(false, 12, false),
      });
      renderPage(undefined, alice);

      expect(await screen.findByText("12 j'aime")).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /J'aime/ })).not.toBeInTheDocument();
    });

    it('asks a visitor to sign in to like', async () => {
      stubBackend({ [templateRoute]: () => Response.json(chips) });
      renderPage();

      expect(await screen.findByRole('link', { name: 'Se connecter pour aimer' })).toHaveAttribute(
        'href',
        '/login',
      );
      expect(screen.getByText("12 j'aime")).toBeInTheDocument();
    });
  });

  describe('favorites', () => {
    const favoriteRoute: string = `/marketplace/templates/${templateId}/favorite`;

    function favoriteState(favorited: boolean, canFavorite: boolean = true): Response {
      return Response.json({ favorited, can_favorite: canFavorite });
    }

    it('lets a signed-in user add the template to their favorites, then remove it', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(chips),
        [`GET ${favoriteRoute}`]: () => favoriteState(false),
        [`PUT ${favoriteRoute}`]: () => favoriteState(true),
        [`DELETE ${favoriteRoute}`]: () => favoriteState(false),
      });
      renderPage(undefined, alice);

      fireEvent.click(await screen.findByRole('button', { name: 'Favori', pressed: false }));

      fireEvent.click(await screen.findByRole('button', { name: 'Favori', pressed: true }));

      expect(
        await screen.findByRole('button', { name: 'Favori', pressed: false }),
      ).toBeInTheDocument();
    });

    it('says why an account without a confirmed email cannot add a favorite', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(chips),
        [`GET ${favoriteRoute}`]: () => favoriteState(false),
        [`PUT ${favoriteRoute}`]: () => errorResponse(403, 'email_not_verified'),
      });
      renderPage(undefined, alice);

      fireEvent.click(await screen.findByRole('button', { name: 'Favori' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(/e-mail/i);
    });

    it('shows no favorite button to the owner', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(chips),
        [`GET ${favoriteRoute}`]: () => favoriteState(false, false),
      });
      renderPage(undefined, alice);

      await screen.findByRole('heading', { level: 1, name: 'Chips' });
      await waitFor(() =>
        expect(screen.queryByRole('button', { name: 'Favori' })).not.toBeInTheDocument(),
      );
    });

    it('asks a visitor to sign in to add a favorite', async () => {
      stubBackend({ [templateRoute]: () => Response.json(chips) });
      renderPage();

      expect(
        await screen.findByRole('link', { name: 'Se connecter pour ajouter aux favoris' }),
      ).toHaveAttribute('href', '/login');
    });
  });

  describe('copies', () => {
    const copyRoute: string = `/marketplace/templates/${templateId}/copy`;
    const copyable: PublicTemplate = { ...chips, copy_allowed: true };

    it('copies the template into the templates of the user, then opens the copy', async () => {
      const fetchMock: BackendMock = stubBackend({
        [templateRoute]: () => Response.json(copyable),
        [`GET ${copyRoute}`]: () => Response.json({ can_copy: true }),
        [`POST ${copyRoute}`]: () => Response.json({ id: 'copy-id' }, { status: 201 }),
      });
      renderPage(undefined, alice);

      expect(
        await screen.findByText("Votre copie est privée et indique le modèle d'origine."),
      ).toBeInTheDocument();
      fireEvent.click(screen.getByRole('button', { name: 'Copier dans mes modèles' }));

      expect(await screen.findByRole('heading', { name: 'Éditeur' })).toBeInTheDocument();
      expect(fetchMock.mock.calls.map(([request]) => request.method)).toContain('POST');
    });

    it('says why the template cannot be copied', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(copyable),
        [`GET ${copyRoute}`]: () => Response.json({ can_copy: true }),
        [`POST ${copyRoute}`]: () => errorResponse(409, 'copy_not_allowed'),
      });
      renderPage(undefined, alice);

      fireEvent.click(await screen.findByRole('button', { name: 'Copier dans mes modèles' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(
        "Le propriétaire de ce modèle n'autorise pas les copies.",
      );
    });

    it('says when the account created too many templates in the last hour', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(copyable),
        [`GET ${copyRoute}`]: () => Response.json({ can_copy: true }),
        [`POST ${copyRoute}`]: () =>
          errorResponse(429, 'template_creation_limit_reached', { params: { max_templates: 20 } }),
      });
      renderPage(undefined, alice);

      fireEvent.click(await screen.findByRole('button', { name: 'Copier dans mes modèles' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(
        "Vous avez créé 20 modèles dans l'heure : réessayez un peu plus tard.",
      );
    });

    it('shows no copy button to the owner', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(copyable),
        [`GET ${copyRoute}`]: () => Response.json({ can_copy: false }),
      });
      const { queryClient } = renderPage(undefined, alice);

      await waitFor(() =>
        expect(queryClient.getQueryState(copyStateQueryKey(templateId))?.status).toBe('success'),
      );
      await act(() => new Promise((resolve) => setTimeout(resolve)));
      expect(
        screen.queryByRole('button', { name: 'Copier dans mes modèles' }),
      ).not.toBeInTheDocument();
    });

    it('still offers the copy when its state cannot be loaded, and lets the copy say why', async () => {
      stubBackend({
        [templateRoute]: () => Response.json(copyable),
        [`GET ${copyRoute}`]: () => errorResponse(500, 'http_error'),
        [`POST ${copyRoute}`]: () => errorResponse(409, 'cannot_copy_own_template'),
      });
      renderPage(undefined, alice);

      fireEvent.click(await screen.findByRole('button', { name: 'Copier dans mes modèles' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Ce modèle est déjà dans vos modèles.',
      );
    });

    it('asks a visitor to sign in to copy, only when copies are allowed', async () => {
      stubBackend({ [templateRoute]: () => Response.json(copyable) });
      renderPage();

      expect(await screen.findByRole('link', { name: 'Se connecter pour copier' })).toHaveAttribute(
        'href',
        '/login',
      );
    });

    it('offers no copy when the owner does not allow it', async () => {
      stubBackend({ [templateRoute]: () => Response.json(chips) });
      renderPage();

      await screen.findByRole('heading', { level: 1, name: 'Chips' });
      expect(
        screen.queryByRole('link', { name: 'Se connecter pour copier' }),
      ).not.toBeInTheDocument();
    });

    it('credits the lineage, with a link only to the ancestors still listed', async () => {
      stubBackend({
        [templateRoute]: () =>
          Response.json({
            ...chips,
            lineage: [
              {
                template_id: 'parent-id',
                name: "Chips de l'apéro",
                owner_name: 'Noé',
                removed_by_moderation: false,
              },
              {
                template_id: null,
                name: 'Snacks salés',
                owner_name: null,
                removed_by_moderation: false,
              },
            ],
          } satisfies PublicTemplate),
      });
      renderPage();

      expect(await screen.findByRole('link', { name: "« Chips de l'apéro »" })).toHaveAttribute(
        'href',
        '/marketplace/templates/parent-id',
      );
      expect(screen.getByText(/copié depuis/)).toHaveTextContent(
        "copié depuis « Chips de l'apéro » par Noé, lui-même copié depuis « Snacks salés »",
      );
      expect(screen.queryByRole('link', { name: '« Snacks salés »' })).not.toBeInTheDocument();
    });

    it('credits an ancestor removed by moderation without its name', async () => {
      stubBackend({
        [templateRoute]: () =>
          Response.json({
            ...chips,
            lineage: [
              { template_id: null, name: null, owner_name: null, removed_by_moderation: true },
              {
                template_id: 'original-id',
                name: 'Snacks salés',
                owner_name: 'Noé',
                removed_by_moderation: false,
              },
            ],
          } satisfies PublicTemplate),
      });
      renderPage();

      expect(await screen.findByText(/copié depuis/)).toHaveTextContent(
        'copié depuis un modèle retiré par la modération, lui-même copié depuis « Snacks salés » par Noé',
      );
      expect(screen.getByRole('link', { name: '« Snacks salés »' })).toHaveAttribute(
        'href',
        '/marketplace/templates/original-id',
      );
    });
  });
});
