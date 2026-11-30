import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { setAccessToken } from '../api/client';
import App from '../App';
import { changeLanguage } from '../i18n';
import { DARK_CLASS } from '../constants/theme';
import { renderWithQueryClient } from '../test/renderWithQueryClient';
import {
  alice,
  errorResponse,
  signedInSession,
  stubBackend,
  unauthorized,
} from '../test/stubBackend';

function CurrentSearch() {
  const { search } = useLocation();
  return <output aria-label="Paramètres de l'adresse">{search}</output>;
}

function renderAppAt(path: string) {
  return renderWithQueryClient(
    <MemoryRouter initialEntries={[path]}>
      <App />
      <CurrentSearch />
    </MemoryRouter>,
  );
}

async function openPanel(): Promise<HTMLElement> {
  fireEvent.click(await screen.findByRole('button', { name: 'Paramètres' }));
  return screen.getByRole('dialog', { name: 'Paramètres' });
}

describe('SettingsPanel', () => {
  afterEach(async () => {
    setAccessToken(null);
    vi.unstubAllGlobals();
    await changeLanguage('fr');
  });

  it('opens from the gear button and closes with its close button', async () => {
    stubBackend({ 'POST /auth/refresh': unauthorized });
    renderAppAt('/login');

    const panel: HTMLElement = await openPanel();
    expect(panel).toBeVisible();

    fireEvent.click(within(panel).getByRole('button', { name: 'Fermer' }));

    expect(screen.queryByRole('dialog', { name: 'Paramètres' })).not.toBeInTheDocument();
  });

  it('changes the theme and the language from the panel', async () => {
    stubBackend({ 'POST /auth/refresh': unauthorized });
    renderAppAt('/login');
    const panel: HTMLElement = await openPanel();

    fireEvent.change(within(panel).getByLabelText('Thème'), { target: { value: 'dark' } });
    fireEvent.change(within(panel).getByLabelText('Langue'), { target: { value: 'en' } });

    expect(document.documentElement).toHaveClass(DARK_CLASS);
    expect(await screen.findByRole('dialog', { name: 'Settings' })).toBeVisible();
  });

  it('links to the legal pages, signed out too', async () => {
    stubBackend({ 'POST /auth/refresh': unauthorized });
    renderAppAt('/login');

    const panel: HTMLElement = await openPanel();

    expect(within(panel).getByRole('heading', { name: 'Informations' })).toBeInTheDocument();
    expect(
      within(panel).getByRole('link', { name: 'Politique de confidentialité' }),
    ).toHaveAttribute('href', '/privacy');
    expect(within(panel).getByRole('link', { name: "Conditions d'utilisation" })).toHaveAttribute(
      'href',
      '/terms',
    );
    expect(within(panel).getByRole('link', { name: 'Mentions légales' })).toHaveAttribute(
      'href',
      '/legal',
    );
  });

  it('hides the account section when signed out', async () => {
    stubBackend({ 'POST /auth/refresh': unauthorized });
    renderAppAt('/login');

    const panel: HTMLElement = await openPanel();

    expect(within(panel).queryByRole('heading', { name: 'Compte' })).not.toBeInTheDocument();
    expect(
      within(panel).queryByRole('button', { name: 'Supprimer mon compte' }),
    ).not.toBeInTheDocument();
    expect(
      within(panel).queryByRole('button', { name: 'Télécharger mes données' }),
    ).not.toBeInTheDocument();
  });

  it('downloads the data of the account as a dated JSON file', async () => {
    stubBackend({
      ...signedInSession,
      'GET /auth/me/export': () => Response.json({ account: { email: alice.email } }),
    });
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    renderAppAt('/');
    await screen.findByRole('heading', { level: 1, name: 'Prêt pour une partie, Alice ?' });
    const panel: HTMLElement = await openPanel();

    fireEvent.click(within(panel).getByRole('button', { name: 'Télécharger mes données' }));

    expect(await within(panel).findByRole('status')).toHaveTextContent('Données téléchargées.');
    const link: HTMLAnchorElement = click.mock.contexts[0] as HTMLAnchorElement;
    expect(link.download).toMatch(/^tierlist-donnees-\d{4}-\d{2}-\d{2}\.json$/);
    click.mockRestore();
  });

  it('says when the data can be downloaded again after a recent download', async () => {
    stubBackend({
      ...signedInSession,
      'GET /auth/me/export': () =>
        errorResponse(429, 'account_export_too_soon', {
          params: { retry_at: '2026-11-30T18:43:00Z' },
        }),
    });
    renderAppAt('/');
    await screen.findByRole('heading', { level: 1, name: 'Prêt pour une partie, Alice ?' });
    const panel: HTMLElement = await openPanel();

    fireEvent.click(within(panel).getByRole('button', { name: 'Télécharger mes données' }));

    expect(await within(panel).findByRole('alert')).toHaveTextContent(
      /^Vos données viennent d'être téléchargées. Vous pourrez recommencer à \d{2}:\d{2}\.$/,
    );
  });

  it('deletes the account from the panel, then closes it on the login page', async () => {
    stubBackend({
      ...signedInSession,
      'DELETE /auth/me': () => new Response(null, { status: 204 }),
    });
    renderAppAt('/');
    await screen.findByRole('heading', { level: 1, name: 'Prêt pour une partie, Alice ?' });
    const panel: HTMLElement = await openPanel();
    expect(within(panel).getByRole('heading', { name: 'Compte' })).toBeInTheDocument();

    fireEvent.click(within(panel).getByRole('button', { name: 'Supprimer mon compte' }));
    const deletion: HTMLElement = screen.getByRole('dialog', { name: 'Supprimer mon compte' });
    fireEvent.change(within(deletion).getByLabelText('Mot de passe'), {
      target: { value: 'secret' },
    });
    fireEvent.click(within(deletion).getByRole('button', { name: 'Supprimer définitivement' }));

    expect(await screen.findByRole('heading', { name: 'Connexion' })).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByRole('dialog', { name: 'Paramètres' })).not.toBeInTheDocument(),
    );
  });

  it('reopens the account deletion in the panel after a Google sign-in', async () => {
    stubBackend(signedInSession);

    renderAppAt('/?confirm=delete-account');

    expect(await screen.findByRole('dialog', { name: 'Supprimer mon compte' })).toBeVisible();
    expect(screen.getByRole('dialog', { name: 'Paramètres' })).toBeVisible();
  });

  it('removes only its own step from the address when it reopens the deletion', async () => {
    stubBackend(signedInSession);

    renderAppAt('/?confirm=delete-account&from=mail');

    expect(await screen.findByRole('dialog', { name: 'Supprimer mon compte' })).toBeVisible();
    await waitFor(() =>
      expect(screen.getByLabelText("Paramètres de l'adresse")).toHaveTextContent('?from=mail'),
    );
  });
});
