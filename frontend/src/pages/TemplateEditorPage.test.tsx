import { act, fireEvent, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import { afterEach, describe, expect, it, type MockInstance, vi } from 'vitest';

import type { User } from '../api/auth';
import type { UploadedImage } from '../api/images';
import type { Template, Tier, Tile } from '../api/templates';
import { BULK_IMAGE_UPLOAD_CONCURRENCY } from '../constants/images';
import { type FileDataTransfer, fileDataTransfer } from '../test/fileDataTransfer';
import { renderWithQueryClient } from '../test/renderWithQueryClient';
import { aliceRoom } from '../test/fixtures/rooms';
import {
  alice,
  calledRoutes,
  errorResponse,
  signedInSession,
  stubBackend,
  unverifiedAlice,
  unverifiedSession,
  type BackendMock,
} from '../test/stubBackend';
import { TemplateEditorPage } from './TemplateEditorPage';

const templateId: string = '5d0c2a8e-1f3b-4c7a-9e21-3a4b5c6d7e01';
const templateUrl: string = `/templates/${templateId}`;
const neverAnswers = (): Promise<Response> => new Promise<Response>(() => {});

function makeTier(name: string, position: number, color = '#FF7F7F'): Tier {
  return { id: `tier-${name}`, name, color, position };
}

function makeTile(text: string, position: number): Tile {
  return {
    id: `tile-${text}`,
    text,
    image_url: null,
    image_removed: false,
    image_status: null,
    image_moderation_reason: null,
    position,
  };
}

function makeTemplate(tiers: Tier[], name = 'Chips', tiles: Tile[] = []): Template {
  return {
    id: templateId,
    name,
    tags: [],
    created_at: '2026-10-05T12:00:00Z',
    updated_at: '2026-10-05T12:00:00Z',
    tiers: tiers.map((tier, position) => ({ ...tier, position })),
    tiles: tiles.map((tile, position) => ({ ...tile, position })),
    max_tiles: 32,
    max_tags: 5,
    official: false,
    featured: false,
    editing_by_name: null,
    editing_until: null,
    forks_allowed: false,
    copied_from: null,
    copied_from_removed_by_moderation: false,
    moderation: 'none',
    moderation_reason: null,
    visibility: 'private',
    first_made_public_at: null,
  };
}

const [tierS, tierA, tierB]: Tier[] = [makeTier('S', 0), makeTier('A', 1), makeTier('B', 2)];
const chips: Template = makeTemplate([tierS, tierA, tierB]);

function renderEditor(url: string = templateUrl, currentUser: User = alice) {
  return renderWithQueryClient(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path="/templates/:templateId" element={<TemplateEditorPage />} />
        <Route path="/r/:code" element={<h1>Lobby</h1>} />
      </Routes>
    </MemoryRouter>,
    { currentUser },
  );
}

const [pizza, sushi]: Tile[] = [makeTile('Pizza', 0), makeTile('Sushi', 1)];
function withTiles(tiles: Tile[]): Template {
  return makeTemplate([tierS, tierA, tierB], 'Chips', tiles);
}

function displayedTileTexts(): string[] {
  return screen
    .queryAllByRole('textbox', { name: /^Texte de la tuile/ })
    .map((input) => (input as HTMLInputElement).value);
}

function displayedTierNames(): string[] {
  return screen
    .getAllByRole('textbox', { name: /^Nom du tier/ })
    .map((input) => (input as HTMLInputElement).value);
}

async function requestBody(fetchMock: BackendMock, method: string): Promise<unknown> {
  const call: [request: Request] | undefined = fetchMock.mock.calls.find(
    ([request]) => request.method === method,
  );
  return call?.[0].json();
}

describe('TemplateEditorPage', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('shows the template name and its tiers in order', async () => {
    stubBackend({ [`GET ${templateUrl}`]: () => Response.json(chips) });

    renderEditor();

    expect(await screen.findByRole('heading', { name: 'Chips' })).toBeInTheDocument();
    expect(screen.getByRole('textbox', { name: 'Nom du modèle' })).toHaveValue('Chips');
    expect(displayedTierNames()).toEqual(['S', 'A', 'B']);
    expect(screen.getByRole('link', { name: 'Retour à mes modèles' })).toHaveAttribute(
      'href',
      '/templates',
    );
  });

  it('shows an error when the template does not exist', async () => {
    stubBackend({ [`GET ${templateUrl}`]: () => errorResponse(404, 'template_not_found') });

    renderEditor();

    expect(await screen.findByRole('alert')).toHaveTextContent('Ce modèle est introuvable.');
  });

  it('shows the not found page for an address that is not a template, without a request', async () => {
    const fetchMock: BackendMock = stubBackend({});

    renderEditor('/templates/removed');

    expect(await screen.findByRole('heading', { name: 'Page introuvable' })).toBeInTheDocument();
    expect(calledRoutes(fetchMock)).toEqual([]);
  });

  it('says why a template hidden by the moderation can no longer start a room', async () => {
    stubBackend({
      [`GET ${templateUrl}`]: () =>
        Response.json({ ...chips, moderation: 'hidden', moderation_reason: 'Harcèlement' }),
    });

    renderEditor();

    const title: HTMLElement = await screen.findByRole('heading', {
      name: 'Masqué par la modération',
    });
    const notice: HTMLElement = title.closest('section') as HTMLElement;
    expect(notice).toHaveAttribute('role', 'status');
    expect(notice).toHaveTextContent('Motif : Harcèlement');
    expect(notice).toHaveTextContent('Vous pouvez encore le modifier');
    expect(screen.getByRole('textbox', { name: 'Nom du modèle' })).toBeEnabled();
    expect(
      screen.queryByRole('button', { name: 'Créer une salle avec Chips' }),
    ).not.toBeInTheDocument();
  });

  it('creates a room from the open template and opens its lobby', async () => {
    const fetchMock: BackendMock = stubBackend({
      [`GET ${templateUrl}`]: () => Response.json(chips),
      'POST /rooms': () => Response.json(aliceRoom, { status: 201 }),
    });
    renderEditor();

    fireEvent.click(await screen.findByRole('button', { name: 'Créer une salle avec Chips' }));

    expect(await screen.findByRole('heading', { name: 'Lobby' })).toBeInTheDocument();
    expect(await requestBody(fetchMock, 'POST')).toEqual({ template_id: templateId });
  });

  describe('visibility', () => {
    const visibilityUrl: string = `${templateUrl}/visibility`;
    const playable: Template = withTiles([pizza]);
    const madePublic: Template = {
      ...playable,
      visibility: 'public',
      first_made_public_at: '2026-10-31T10:00:00Z',
    };
    const emailNotice: string = 'Confirmez votre adresse e-mail pour rendre un modèle public.';
    const publicDescription: string =
      'Tout le monde peut le trouver et y jouer. Votre pseudo est visible.';

    function visibilityOption(name: 'Privé' | 'Public'): HTMLElement {
      return screen.getByRole('radio', { name });
    }

    it('makes the template public and shows the date of its first publication', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(playable),
        [`PUT ${visibilityUrl}`]: () => Response.json(madePublic),
      });
      renderEditor();
      await screen.findByRole('heading', { name: 'Chips' });
      expect(visibilityOption('Privé')).toBeChecked();
      expect(visibilityOption('Privé')).toHaveAccessibleDescription(
        'Vous seul pouvez créer une salle avec ce modèle.',
      );

      fireEvent.click(visibilityOption('Public'));

      expect(
        await screen.findByText('Première publication le 31 octobre 2026'),
      ).toBeInTheDocument();
      expect(visibilityOption('Public')).toBeChecked();
      expect(screen.getByRole('link', { name: 'Voir la page publique' })).toHaveAttribute(
        'href',
        `/marketplace/templates/${templateId}`,
      );
      await expect(requestBody(fetchMock, 'PUT')).resolves.toEqual({ visibility: 'public' });
    });

    it('shows the choice at once, and takes it back when the backend refuses it', async () => {
      let answerRefusal: (response: Response) => void = () => {};
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(playable),
        [`PUT ${visibilityUrl}`]: () =>
          new Promise<Response>((resolve) => {
            answerRefusal = resolve;
          }),
      });
      renderEditor();
      await screen.findByRole('heading', { name: 'Chips' });

      fireEvent.click(visibilityOption('Public'));

      await waitFor(() => expect(visibilityOption('Public')).toBeChecked());
      answerRefusal(errorResponse(409, 'template_hidden'));
      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Ce modèle est masqué par la modération',
      );
      await waitFor(() => expect(visibilityOption('Privé')).toBeChecked());
    });

    it('asks to confirm the email first, and sends the email again', async () => {
      const fetchMock: BackendMock = stubBackend({
        ...unverifiedSession,
        [`GET ${templateUrl}`]: () => Response.json(playable),
        'POST /auth/email/verification': () => new Response(null, { status: 204 }),
      });
      renderEditor(templateUrl, unverifiedAlice);
      await screen.findByRole('heading', { name: 'Chips' });

      expect(visibilityOption('Public')).toBeEnabled();
      expect(visibilityOption('Public')).toHaveAccessibleDescription(
        `${publicDescription} ${emailNotice}`,
      );
      fireEvent.click(screen.getByRole('button', { name: "Renvoyer l'e-mail" }));

      expect(await screen.findByText(/^E-mail envoyé\./)).toHaveAttribute('role', 'status');
      expect(calledRoutes(fetchMock)).toContain('POST /auth/email/verification');
      expect(calledRoutes(fetchMock)).not.toContain(`PUT ${visibilityUrl}`);
    });

    it('hides the email notice once the account read again has a confirmed email', async () => {
      const fetchMock: BackendMock = stubBackend({
        ...signedInSession,
        [`GET ${templateUrl}`]: () => Response.json(playable),
      });
      renderEditor(templateUrl, unverifiedAlice);
      await screen.findByRole('heading', { name: 'Chips' });

      await waitFor(() => expect(screen.queryByText(emailNotice)).not.toBeInTheDocument());
      expect(calledRoutes(fetchMock)).toContain('GET /auth/me');
      expect(visibilityOption('Public')).toHaveAccessibleDescription(publicDescription);
    });

    it('reads the account again when an email cached as unconfirmed was confirmed meanwhile', async () => {
      const fetchMock: BackendMock = stubBackend({
        ...signedInSession,
        [`GET ${templateUrl}`]: () => Response.json(playable),
        [`PUT ${visibilityUrl}`]: () => Response.json(madePublic),
      });
      renderEditor(templateUrl, unverifiedAlice);
      await screen.findByRole('heading', { name: 'Chips' });

      fireEvent.click(visibilityOption('Public'));

      expect(
        await screen.findByText('Première publication le 31 octobre 2026'),
      ).toBeInTheDocument();
      await waitFor(() => expect(calledRoutes(fetchMock)).toContain('GET /auth/me'));
      expect(screen.queryByText(emailNotice)).not.toBeInTheDocument();
    });

    it('shows the email notice when the backend refuses an unconfirmed email', async () => {
      const fetchMock: BackendMock = stubBackend({
        ...unverifiedSession,
        [`GET ${templateUrl}`]: () => Response.json(playable),
        [`PUT ${visibilityUrl}`]: () => errorResponse(403, 'email_not_verified'),
      });
      renderEditor();
      await screen.findByRole('heading', { name: 'Chips' });

      fireEvent.click(visibilityOption('Public'));

      expect(await screen.findByText(emailNotice)).toBeInTheDocument();
      await waitFor(() => expect(visibilityOption('Privé')).toBeChecked());
      expect(screen.getByRole('button', { name: "Renvoyer l'e-mail" })).toBeVisible();
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
      expect(calledRoutes(fetchMock)).toContain('GET /auth/me');
    });

    it('cannot make a template without tiles public, and says why', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(chips) });

      renderEditor();
      await screen.findByRole('heading', { name: 'Chips' });

      expect(visibilityOption('Public')).toBeDisabled();
      expect(visibilityOption('Public')).toHaveAccessibleDescription(
        `${publicDescription} Ajoutez au moins une tuile pour le rendre public.`,
      );
    });

    it('cannot make a hidden template public, and says why', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () =>
          Response.json({ ...playable, moderation: 'hidden', moderation_reason: 'Harcèlement' }),
      });

      renderEditor();
      await screen.findByRole('heading', { name: 'Chips' });

      expect(visibilityOption('Public')).toBeDisabled();
      expect(visibilityOption('Public')).toHaveAccessibleDescription(
        `${publicDescription} Masqué par la modération : il ne peut pas être rendu public.`,
      );
    });

    it('says that a hidden public template does not appear among the public templates', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () =>
          Response.json({ ...madePublic, moderation: 'hidden', moderation_reason: 'Harcèlement' }),
      });

      renderEditor();
      await screen.findByRole('heading', { name: 'Chips' });

      expect(visibilityOption('Public')).toBeChecked();
      expect(visibilityOption('Privé')).toBeEnabled();
      expect(
        screen.getByText("Masqué par la modération : il n'apparaît pas dans les modèles publics."),
      ).toBeInTheDocument();
      expect(screen.queryByText(/Première publication/)).not.toBeInTheDocument();
      expect(screen.queryByRole('link', { name: 'Voir la page publique' })).not.toBeInTheDocument();
    });
  });

  describe('tags', () => {
    const tagsUrl: string = `${templateUrl}/tags`;
    const withTags = (tags: string[]): Template => ({ ...chips, tags });

    function tagInput(): Promise<HTMLElement> {
      return screen.findByRole('textbox', { name: 'Ajouter une étiquette' });
    }

    it('adds a tag with Enter and empties the field once it is saved', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTags(['snacks'])),
        [`PUT ${tagsUrl}`]: () => Response.json(withTags(['snacks', 'Soirée'])),
      });
      renderEditor();
      const input: HTMLElement = await tagInput();

      fireEvent.change(input, { target: { value: '  Soirée ' } });
      fireEvent.keyDown(input, { key: 'Enter' });

      const tagList: HTMLElement = await screen.findByRole('list', {
        name: 'Étiquettes du modèle',
      });
      await waitFor(() => expect(within(tagList).getAllByRole('listitem')).toHaveLength(2));
      expect(input).toHaveValue('');
      expect(screen.getByText('2 / 5')).toBeInTheDocument();
      await expect(requestBody(fetchMock, 'PUT')).resolves.toEqual({ tags: ['snacks', 'Soirée'] });
    });

    it('adds the tag being typed when the field loses focus', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PUT ${tagsUrl}`]: () => Response.json(withTags(['party'])),
      });
      renderEditor();
      const input: HTMLElement = await tagInput();

      fireEvent.change(input, { target: { value: 'party' } });
      fireEvent.blur(input);

      expect(await screen.findByText('party')).toBeInTheDocument();
      await expect(requestBody(fetchMock, 'PUT')).resolves.toEqual({ tags: ['party'] });
    });

    it('sends nothing for a blank tag, and Escape empties the field', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
      });
      renderEditor();
      const input: HTMLElement = await tagInput();

      fireEvent.change(input, { target: { value: '   ' } });
      fireEvent.keyDown(input, { key: 'Enter' });
      fireEvent.change(input, { target: { value: 'draft' } });
      fireEvent.keyDown(input, { key: 'Escape' });

      expect(input).toHaveValue('');
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    it('removes a tag and moves the focus to the next remove button', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTags(['snacks', 'party', 'food'])),
        [`PUT ${tagsUrl}`]: () => Response.json(withTags(['snacks', 'food'])),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: "Retirer l'étiquette « party »" }));

      await waitFor(() =>
        expect(screen.getByRole('button', { name: "Retirer l'étiquette « food »" })).toHaveFocus(),
      );
      expect(screen.queryByText('party')).not.toBeInTheDocument();
      await expect(requestBody(fetchMock, 'PUT')).resolves.toEqual({ tags: ['snacks', 'food'] });
    });

    it('says when the added tag was already there', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTags(['Soirée'])),
        [`PUT ${tagsUrl}`]: () => Response.json(withTags(['Soirée'])),
      });
      renderEditor();
      const input: HTMLElement = await tagInput();

      fireEvent.change(input, { target: { value: 'soiree' } });
      fireEvent.keyDown(input, { key: 'Enter' });

      expect(await screen.findByText('Cette étiquette est déjà là.')).toBeInTheDocument();
    });

    it('replaces the field by a sentence once the template has five tags', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTags(['a', 'b', 'c', 'd', 'e'])),
      });
      renderEditor();

      expect(
        await screen.findByText('5 étiquettes au plus : retirez-en une pour en ajouter une autre.'),
      ).toBeInTheDocument();
      expect(
        screen.queryByRole('textbox', { name: 'Ajouter une étiquette' }),
      ).not.toBeInTheDocument();
    });

    it('keeps the typed tag and shows the error when the backend refuses it', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PUT ${tagsUrl}`]: () => errorResponse(422, 'invalid_tag'),
      });
      renderEditor();
      const input: HTMLElement = await tagInput();

      fireEvent.change(input, { target: { value: '!!!' } });
      fireEvent.keyDown(input, { key: 'Enter' });

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Une étiquette contient au moins une lettre ou un chiffre (alphabet latin).',
      );
      expect(input).toHaveValue('!!!');
      expect(input).toHaveAttribute('aria-invalid', 'true');
    });
  });

  describe('template name', () => {
    it('renames the template when the field is validated', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}`]: () =>
          Response.json(makeTemplate([tierS, tierA, tierB], 'Crisps')),
      });
      renderEditor();
      const nameField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du modèle',
      });

      fireEvent.change(nameField, { target: { value: 'Crisps' } });
      fireEvent.submit(nameField);

      expect(await screen.findByRole('heading', { name: 'Crisps' })).toBeInTheDocument();
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ name: 'Crisps' });
    });

    it('replaces the draft with the name saved by the backend', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}`]: () =>
          Response.json(makeTemplate([tierS, tierA, tierB], 'Name saved by the backend')),
      });
      renderEditor();
      const nameField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du modèle',
      });

      fireEvent.change(nameField, { target: { value: 'Crisps' } });
      fireEvent.blur(nameField);

      await waitFor(() =>
        expect(screen.getByRole('textbox', { name: 'Nom du modèle' })).toHaveValue(
          'Name saved by the backend',
        ),
      );
    });

    it('brings back the saved name with Escape, and leaving the field then sends nothing', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
      });
      renderEditor();
      const nameField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du modèle',
      });

      fireEvent.change(nameField, { target: { value: 'Crisps' } });
      fireEvent.keyDown(nameField, { key: 'Escape' });
      fireEvent.blur(nameField);

      expect(nameField).toHaveValue('Chips');
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    it('sends nothing when the name did not change', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
      });
      renderEditor();
      const nameField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du modèle',
      });

      fireEvent.change(nameField, { target: { value: '  Chips ' } });
      fireEvent.blur(nameField);

      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    it('shows the field error when the name is blank', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}`]: () =>
          errorResponse(422, 'validation_error', {
            errors: [
              {
                field: 'body.name',
                message: 'String should have at least 1 character',
                code: 'string_too_short',
                params: { min_length: 1 },
              },
            ],
          }),
      });
      renderEditor();
      const nameField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du modèle',
      });

      fireEvent.change(nameField, { target: { value: '   ' } });
      fireEvent.blur(nameField);

      expect(await screen.findByText('Au moins 1 caractère.')).toBeInTheDocument();
      expect(nameField).toHaveAttribute('aria-invalid', 'true');
    });
  });

  describe('tiers', () => {
    it('renames a tier when the field loses focus', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: () =>
          Response.json(makeTemplate([{ ...tierS, name: 'Top' }, tierA, tierB])),
      });
      renderEditor();
      const firstTierName: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du tier 1',
      });

      fireEvent.change(firstTierName, { target: { value: 'Top' } });
      fireEvent.blur(firstTierName);

      await waitFor(() => expect(displayedTierNames()).toEqual(['Top', 'A', 'B']));
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ name: 'Top' });
    });

    it('shows a long tier name in a field that wraps, and saves it with Enter', async () => {
      const longName: string = 'Je tuerai pour en remanger';
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: () =>
          Response.json(makeTemplate([{ ...tierS, name: longName }, tierA, tierB])),
      });
      renderEditor();
      const firstTierName: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du tier 1',
      });

      expect(firstTierName.tagName).toBe('TEXTAREA');
      fireEvent.change(firstTierName, { target: { value: longName } });
      const enterKept: boolean = fireEvent.keyDown(firstTierName, { key: 'Enter' });

      expect(enterKept).toBe(false);
      await waitFor(() => expect(displayedTierNames()).toEqual([longName, 'A', 'B']));
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ name: longName });
    });

    it('turns a pasted line break of a tier name into a space', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: () =>
          Response.json(makeTemplate([{ ...tierS, name: 'Très bon' }, tierA, tierB])),
      });
      renderEditor();
      const firstTierName: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du tier 1',
      });

      fireEvent.change(firstTierName, { target: { value: 'Très\nbon' } });
      fireEvent.blur(firstTierName);

      await expect.poll(() => requestBody(fetchMock, 'PATCH')).toEqual({ name: 'Très bon' });
    });

    it('replaces the draft with the tier name saved by the backend', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: () =>
          Response.json(makeTemplate([{ ...tierS, name: 'Saved' }, tierA, tierB])),
      });
      renderEditor();
      const tierField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du tier 1',
      });

      fireEvent.change(tierField, { target: { value: 'Draft' } });
      fireEvent.blur(tierField);

      await waitFor(() => expect(displayedTierNames()).toEqual(['Saved', 'A', 'B']));
    });

    it('moves a tier with the move down button', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: () =>
          Response.json(makeTemplate([tierA, tierS, tierB])),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Descendre S' }));

      await waitFor(() => expect(displayedTierNames()).toEqual(['A', 'S', 'B']));
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ position: 1 });
    });

    it('cannot move the first tier up nor the last one down', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(chips) });

      renderEditor();

      expect(await screen.findByRole('button', { name: 'Monter S' })).toBeDisabled();
      expect(screen.getByRole('button', { name: 'Descendre B' })).toBeDisabled();
      expect(screen.getByRole('button', { name: 'Monter B' })).toBeEnabled();
    });

    it('adds a tier at the bottom', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`POST ${templateUrl}/tiers`]: () =>
          Response.json(makeTemplate([tierS, tierA, tierB, makeTier('?', 3, '#9AA0B4')]), {
            status: 201,
          }),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Ajouter un tier' }));

      await waitFor(() => expect(displayedTierNames()).toEqual(['S', 'A', 'B', '?']));
      expect(calledRoutes(fetchMock)).toContain(`POST ${templateUrl}/tiers`);
    });

    it('deletes a tier', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`DELETE ${templateUrl}/tiers/${tierA.id}`]: () =>
          Response.json(makeTemplate([tierS, tierB])),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Supprimer le tier A' }));

      await waitFor(() => expect(displayedTierNames()).toEqual(['S', 'B']));
    });

    it('clears the error of a failed deletion once another change succeeds', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`DELETE ${templateUrl}/tiers/${tierB.id}`]: () => errorResponse(500, 'internal_error'),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: () =>
          Response.json(makeTemplate([tierA, tierS, tierB])),
      });
      renderEditor();
      fireEvent.click(await screen.findByRole('button', { name: 'Supprimer le tier B' }));
      expect(await screen.findByRole('alert')).toBeInTheDocument();

      fireEvent.click(screen.getByRole('button', { name: 'Descendre S' }));

      await waitFor(() => expect(displayedTierNames()).toEqual(['A', 'S', 'B']));
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    });

    it('cannot delete the only tier left', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(makeTemplate([tierS])) });

      renderEditor();

      expect(await screen.findByRole('button', { name: 'Supprimer le tier S' })).toBeDisabled();
    });

    it('shows the error code returned by the backend', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`DELETE ${templateUrl}/tiers/${tierB.id}`]: () => errorResponse(409, 'last_tier'),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Supprimer le tier B' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Un modèle garde au moins un tier.',
      );
      expect(displayedTierNames()).toEqual(['S', 'A', 'B']);
    });
  });

  describe('tiles', () => {
    it('shows the tiles in template order with the tile count', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])) });

      renderEditor();

      expect(await screen.findByText('2 / 32 tuiles')).toBeInTheDocument();
      expect(displayedTileTexts()).toEqual(['Pizza', 'Sushi']);
    });

    it('adds a text tile at the end', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza])),
        [`POST ${templateUrl}/tiles`]: () =>
          Response.json(withTiles([pizza, makeTile('Tacos', 1)]), { status: 201 }),
      });
      renderEditor();
      const newTileField: HTMLElement = await screen.findByLabelText('Texte de la nouvelle tuile');

      fireEvent.change(newTileField, { target: { value: 'Tacos' } });
      fireEvent.click(screen.getByRole('button', { name: 'Ajouter la tuile' }));

      await waitFor(() => expect(displayedTileTexts()).toEqual(['Pizza', 'Tacos']));
      await expect(requestBody(fetchMock, 'POST')).resolves.toEqual({ text: 'Tacos' });
      expect(newTileField).toHaveValue('');
    });

    it('highlights the last added tile, and only it after the next addition', async () => {
      const tiles: Tile[] = [pizza];
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles(tiles)),
        [`POST ${templateUrl}/tiles`]: async (request) => {
          const { text }: { text: string } = await request.json();
          tiles.push(makeTile(text, tiles.length));
          return Response.json(withTiles(tiles), { status: 201 });
        },
      });
      renderEditor();
      const newTileField: HTMLElement = await screen.findByLabelText('Texte de la nouvelle tuile');
      const card = (text: string): Element | null =>
        document.querySelector(`[data-tile-id="tile-${text}"]`);

      fireEvent.change(newTileField, { target: { value: 'Tacos' } });
      fireEvent.click(screen.getByRole('button', { name: 'Ajouter la tuile' }));
      await waitFor(() => expect(card('Tacos')).toHaveClass('border-primary'));
      expect(card('Pizza')).not.toHaveClass('border-primary');

      fireEvent.change(newTileField, { target: { value: 'Ramen' } });
      fireEvent.click(screen.getByRole('button', { name: 'Ajouter la tuile' }));
      await waitFor(() => expect(card('Ramen')).toHaveClass('border-primary'));
      expect(card('Tacos')).not.toHaveClass('border-primary');
    });

    it('refuses a new tile without text nor image without calling the backend', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([])),
      });
      renderEditor();
      const newTileField: HTMLElement = await screen.findByLabelText('Texte de la nouvelle tuile');

      fireEvent.change(newTileField, { target: { value: '   ' } });
      fireEvent.click(screen.getByRole('button', { name: 'Ajouter la tuile' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(
        "Une tuile a besoin d'un texte ou d'une image.",
      );
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    it('shows the field error sent by the backend under the new tile text', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([])),
        [`POST ${templateUrl}/tiles`]: () =>
          errorResponse(422, 'validation_error', {
            errors: [
              {
                field: 'body.text',
                message: 'String should have at most 200 characters',
                code: 'string_too_long',
                params: { max_length: 200 },
              },
            ],
          }),
      });
      renderEditor();
      const newTileField: HTMLElement = await screen.findByLabelText('Texte de la nouvelle tuile');

      fireEvent.change(newTileField, { target: { value: 'Tacos' } });
      fireEvent.click(screen.getByRole('button', { name: 'Ajouter la tuile' }));

      expect(await screen.findByText('Au plus 200 caractères.')).toBeInTheDocument();
      expect(newTileField).toHaveAttribute('aria-invalid', 'true');
      expect(displayedTileTexts()).toEqual([]);
    });

    it('shows the limit sent by the backend when the template is full', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza])),
        [`POST ${templateUrl}/tiles`]: () =>
          errorResponse(409, 'tile_limit_reached', { params: { max_tiles: 32 } }),
      });
      renderEditor();

      fireEvent.change(await screen.findByLabelText('Texte de la nouvelle tuile'), {
        target: { value: 'Tacos' },
      });
      fireEvent.click(screen.getByRole('button', { name: 'Ajouter la tuile' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('Un modèle a au plus 32 tuiles.');
    });

    it('disables adding once the template has its maximum number of tiles', async () => {
      const fullTemplate: Template = { ...withTiles([pizza, sushi]), max_tiles: 2 };
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(fullTemplate) });

      renderEditor();

      expect(await screen.findByText('Un modèle a au plus 2 tuiles.')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Ajouter la tuile' })).toBeDisabled();
      expect(screen.getByLabelText('Texte de la nouvelle tuile')).toBeDisabled();
    });

    it('edits the text of a tile', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () =>
          Response.json(withTiles([{ ...pizza, text: 'Pizza 4 fromages' }])),
      });
      renderEditor();
      const tileText: HTMLElement = await screen.findByRole('textbox', {
        name: 'Texte de la tuile 1',
      });

      fireEvent.change(tileText, { target: { value: 'Pizza 4 fromages' } });
      fireEvent.submit(tileText);

      await waitFor(() => expect(displayedTileTexts()).toEqual(['Pizza 4 fromages']));
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ text: 'Pizza 4 fromages' });
    });

    it('replaces the draft with the tile text saved by the backend', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () =>
          Response.json(withTiles([{ ...pizza, text: 'Saved' }, sushi])),
      });
      renderEditor();
      await screen.findByText('2 / 32 tuiles');
      const tileField: HTMLElement = screen.getAllByRole('textbox', {
        name: /^Texte de la tuile/,
      })[0];

      fireEvent.change(tileField, { target: { value: 'Draft' } });
      fireEvent.blur(tileField);

      await waitFor(() => expect(displayedTileTexts()).toEqual(['Saved', 'Sushi']));
    });

    it('shows a moved tile at once, before the answer', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: neverAnswers,
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Déplacer Pizza après' }));

      await waitFor(() => expect(displayedTileTexts()).toEqual(['Sushi', 'Pizza']));
    });

    it('puts a tile back when its move cannot be saved', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () => errorResponse(500, 'internal_error'),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Déplacer Pizza après' }));

      expect(await screen.findByRole('alert')).toBeInTheDocument();
      expect(displayedTileTexts()).toEqual(['Pizza', 'Sushi']);
    });

    it('keeps a tile move on screen when a tier move started earlier is answered first', async () => {
      const answers: Map<string, (response: Response) => void> = new Map();
      const answerLater = (name: string) => (): Promise<Response> =>
        new Promise<Response>((resolve) => answers.set(name, resolve));
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: answerLater('tier'),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: answerLater('tile'),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Descendre S' }));
      fireEvent.click(screen.getByRole('button', { name: 'Déplacer Pizza après' }));
      await waitFor(() => expect(answers.size).toBe(2));
      await act(async () => {
        answers.get('tier')?.(
          Response.json(makeTemplate([tierA, tierS, tierB], 'Chips', [pizza, sushi])),
        );
        await new Promise((resolve) => setTimeout(resolve, 20));
      });

      expect(displayedTierNames()).toEqual(['A', 'S', 'B']);
      expect(displayedTileTexts()).toEqual(['Sushi', 'Pizza']);

      await act(async () => {
        answers.get('tile')?.(
          Response.json(makeTemplate([tierA, tierS, tierB], 'Chips', [sushi, pizza])),
        );
        await new Promise((resolve) => setTimeout(resolve, 20));
      });

      expect(displayedTierNames()).toEqual(['A', 'S', 'B']);
      expect(displayedTileTexts()).toEqual(['Sushi', 'Pizza']);
    });

    it('moves a tile with the move after button', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () => Response.json(withTiles([sushi, pizza])),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Déplacer Pizza après' }));

      await waitFor(() => expect(displayedTileTexts()).toEqual(['Sushi', 'Pizza']));
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ position: 1 });
    });

    it('deletes a tile', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`DELETE ${templateUrl}/tiles/${pizza.id}`]: () => Response.json(withTiles([sushi])),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Supprimer la tuile Pizza' }));

      await waitFor(() => expect(displayedTileTexts()).toEqual(['Sushi']));
      expect(screen.getByText('1 / 32 tuiles')).toBeInTheDocument();
    });
  });
  describe('tile images', () => {
    const uploadedImage: UploadedImage = {
      id: '7a1c2e3f-4b5d-4e6f-8a9b-0c1d2e3f4a5b',
      url: 'https://images.example.com/tacos.webp',
      width: 512,
      height: 512,
    };
    const pizzaWithImage: Tile = { ...pizza, image_url: 'https://images.example.com/pizza.webp' };
    const imageOnlyTile: Tile = {
      id: 'tile-image-only',
      text: null,
      image_url: 'https://images.example.com/only.webp',
      image_removed: false,
      image_status: 'visible',
      image_moderation_reason: null,
      position: 0,
    };

    function pngFile(name: string = 'tacos.png'): File {
      return new File(['png-bytes'], name, { type: 'image/png' });
    }

    function fileInputOf(zoneName: string): HTMLInputElement {
      const zone: HTMLElement = screen.getByRole('button', { name: zoneName });
      const input: HTMLInputElement | null | undefined =
        zone.parentElement?.querySelector('input[type="file"]');
      if (input === null || input === undefined) throw new Error(`no file input for ${zoneName}`);
      return input;
    }

    function dropFile(zoneName: string, file: File) {
      const zone: HTMLElement = screen.getByRole('button', { name: zoneName });
      const dataTransfer: FileDataTransfer = fileDataTransfer(file);
      fireEvent.dragEnter(zone, { dataTransfer });
      fireEvent.dragOver(zone, { dataTransfer });
      fireEvent.drop(zone, { dataTransfer });
    }

    async function rawBodyHasMultipartFileField(request: Request): Promise<boolean> {
      const contentType: string = request.headers.get('content-type') ?? '';
      const body: string = await request.text();
      return contentType.startsWith('multipart/form-data') && body.includes('name="file"');
    }

    it('shows the image of a tile', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(withTiles([pizzaWithImage])) });

      renderEditor();

      const zone: HTMLElement = await screen.findByRole('button', {
        name: "Remplacer l'image de Pizza",
      });
      expect(zone.querySelector('img')).toHaveAttribute('src', pizzaWithImage.image_url);
    });

    it('shows an image removed by the moderation, that the owner can replace', async () => {
      const removedImageTile: Tile = { ...imageOnlyTile, image_url: null, image_removed: true };
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(withTiles([removedImageTile])) });

      renderEditor();

      const zone: HTMLElement = await screen.findByRole('button', {
        name: "Remplacer l'image de Tuile 1",
      });
      expect(within(zone).getByRole('img', { name: 'Image retirée' })).toBeInTheDocument();
      expect(zone.querySelector('img')).toBeNull();
    });

    it.each([
      ['hidden', 'Image masquée par la modération'],
      ['deleted', 'Image supprimée par la modération'],
    ] as const)('says why an image is %s on its tile', async (imageStatus, decision) => {
      const removedImageTile: Tile = {
        ...imageOnlyTile,
        image_url: null,
        image_removed: true,
        image_status: imageStatus,
        image_moderation_reason: 'Violence',
      };
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(withTiles([removedImageTile])) });

      renderEditor();

      expect(await screen.findByText(decision)).toBeInTheDocument();
      expect(screen.getByText('Motif : Violence')).toBeInTheDocument();
    });

    it('adds a tile with an image chosen with the file picker', async () => {
      const uploads: boolean[] = [];
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([])),
        'POST /images': async (request) => {
          uploads.push(await rawBodyHasMultipartFileField(request));
          return Response.json(uploadedImage, { status: 201 });
        },
        [`POST ${templateUrl}/tiles`]: () =>
          Response.json(
            withTiles([{ ...makeTile('Tacos', 0), text: null, image_url: uploadedImage.url }]),
            { status: 201 },
          ),
      });
      renderEditor();
      await screen.findByText('0 / 32 tuiles');

      fireEvent.change(fileInputOf('Ajouter une image à la nouvelle tuile'), {
        target: { files: [pngFile()] },
      });
      const preview: HTMLElement = await screen.findByRole('button', {
        name: "Remplacer l'image de la nouvelle tuile",
      });
      expect(preview.querySelector('img')).toHaveAttribute('src', uploadedImage.url);
      fireEvent.click(screen.getByRole('button', { name: 'Ajouter la tuile' }));

      expect(
        await screen.findByRole('button', { name: "Remplacer l'image de Tuile 1" }),
      ).toBeInTheDocument();
      expect(uploads).toEqual([true]);
      const addRequest: Request | undefined = fetchMock.mock.calls
        .map(([request]) => request)
        .find((request) => request.url.endsWith('/tiles'));
      await expect(addRequest?.json()).resolves.toEqual({ image_id: uploadedImage.id });
      expect(
        screen.getByRole('button', { name: 'Ajouter une image à la nouvelle tuile' }),
      ).toBeInTheDocument();
    });

    it('uploads an image dropped on the new tile', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([])),
        'POST /images': () => Response.json(uploadedImage, { status: 201 }),
      });
      renderEditor();
      await screen.findByText('0 / 32 tuiles');

      dropFile('Ajouter une image à la nouvelle tuile', pngFile());

      expect(
        await screen.findByRole('button', { name: "Remplacer l'image de la nouvelle tuile" }),
      ).toBeInTheDocument();
      expect(calledRoutes(fetchMock)).toContain('POST /images');
    });

    it('replaces the image of a tile with a dropped file', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizzaWithImage])),
        'POST /images': () => Response.json(uploadedImage, { status: 201 }),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () =>
          Response.json(withTiles([{ ...pizza, image_url: uploadedImage.url }])),
      });
      renderEditor();
      await screen.findByRole('button', { name: "Remplacer l'image de Pizza" });

      dropFile("Remplacer l'image de Pizza", pngFile());

      await waitFor(() =>
        expect(
          screen.getByRole('button', { name: "Remplacer l'image de Pizza" }).querySelector('img'),
        ).toHaveAttribute('src', uploadedImage.url),
      );
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({
        image_id: uploadedImage.id,
      });
    });

    it('removes the image of a tile that has a text', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizzaWithImage])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () => Response.json(withTiles([pizza])),
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: "Retirer l'image de Pizza" }));

      expect(
        await screen.findByRole('button', { name: 'Ajouter une image à Pizza' }),
      ).toBeInTheDocument();
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ image_id: null });
    });

    it('offers no image removal on an image-only tile, which would leave it empty, and keeps its text optional', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([imageOnlyTile])),
      });
      renderEditor();

      await screen.findByRole('button', { name: "Remplacer l'image de Tuile 1" });

      expect(screen.queryByRole('button', { name: /^Retirer l'image/ })).not.toBeInTheDocument();
      expect(screen.getByRole('textbox', { name: 'Texte de la tuile 1' })).not.toBeRequired();
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    it('removes the text of a tile that has an image when its field is emptied', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizzaWithImage])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () =>
          Response.json(withTiles([{ ...pizzaWithImage, text: null }])),
      });
      renderEditor();
      const textField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Texte de la tuile 1',
      });

      fireEvent.change(textField, { target: { value: '  ' } });
      fireEvent.blur(textField);

      await expect.poll(() => requestBody(fetchMock, 'PATCH')).toEqual({ text: null });
    });

    it('shows the size limit sent by the backend in megabytes', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([])),
        'POST /images': () =>
          errorResponse(413, 'image_too_large', { params: { max_bytes: 10485760 } }),
      });
      renderEditor();
      await screen.findByText('0 / 32 tuiles');

      fireEvent.change(fileInputOf('Ajouter une image à la nouvelle tuile'), {
        target: { files: [pngFile()] },
      });

      expect(await screen.findByRole('alert')).toHaveTextContent(
        /^L'image est trop lourde : 10\sMo au maximum\.$/,
      );
      expect(
        screen.getByRole('button', { name: 'Ajouter une image à la nouvelle tuile' }),
      ).toBeInTheDocument();
    });

    it('clears the upload error when the image of the new tile is removed', async () => {
      let uploadCount: number = 0;
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([])),
        'POST /images': () => {
          uploadCount += 1;
          return uploadCount === 1
            ? Response.json(uploadedImage, { status: 201 })
            : errorResponse(413, 'image_too_large', { params: { max_bytes: 10485760 } });
        },
      });
      renderEditor();
      await screen.findByText('0 / 32 tuiles');
      fireEvent.change(fileInputOf('Ajouter une image à la nouvelle tuile'), {
        target: { files: [pngFile()] },
      });
      await screen.findByRole('button', { name: "Remplacer l'image de la nouvelle tuile" });
      fireEvent.change(fileInputOf("Remplacer l'image de la nouvelle tuile"), {
        target: { files: [pngFile('big.png')] },
      });
      await screen.findByRole('alert');

      fireEvent.click(screen.getByRole('button', { name: "Retirer l'image de la nouvelle tuile" }));

      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
      expect(
        screen.getByRole('button', { name: 'Ajouter une image à la nouvelle tuile' }),
      ).toBeInTheDocument();
    });

    it('ignores a file dropped outside the image thumbnails', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza])) });
      renderEditor();
      const title: HTMLElement = await screen.findByRole('heading', { name: 'Tuiles' });
      const dataTransfer: FileDataTransfer = fileDataTransfer(pngFile());

      const browserMayRefuseDragOver: boolean = fireEvent.dragOver(title, { dataTransfer });
      const browserMayOpenFileOnDrop: boolean = fireEvent.drop(title, { dataTransfer });

      expect(browserMayRefuseDragOver).toBe(false);
      expect(browserMayOpenFileOnDrop).toBe(false);
      expect(dataTransfer.dropEffect).toBe('none');
    });

    it('clears the refused file message at the next tile action', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () => Response.json(withTiles([sushi, pizza])),
      });
      renderEditor();
      await screen.findByRole('button', { name: 'Ajouter une image à Pizza' });
      dropFile('Ajouter une image à Pizza', new File(['gif'], 'anim.gif', { type: 'image/gif' }));
      expect(await screen.findByRole('alert')).toHaveTextContent(
        "Ce fichier n'est pas une image JPEG, PNG ou WebP.",
      );

      fireEvent.click(screen.getByRole('button', { name: 'Déplacer Pizza après' }));

      await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument());
    });

    it('refuses a file that is not a JPEG, PNG or WebP image without sending it', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([])),
      });
      renderEditor();
      await screen.findByText('0 / 32 tuiles');

      dropFile(
        'Ajouter une image à la nouvelle tuile',
        new File(['gif'], 'anim.gif', { type: 'image/gif' }),
      );

      expect(await screen.findByRole('alert')).toHaveTextContent(
        "Ce fichier n'est pas une image JPEG, PNG ou WebP.",
      );
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    describe('several images at once', () => {
      function imageNumber(index: number): UploadedImage {
        return {
          ...uploadedImage,
          id: `img-${index}`,
          url: `https://images.example.com/${index}.webp`,
        };
      }

      function stubBulkBackend(
        startTiles: Tile[],
        upload: (index: number) => Response | Promise<Response> = (index) =>
          Response.json(imageNumber(index), { status: 201 }),
      ) {
        const tiles: Tile[] = [...startTiles];
        const addedImageIds: string[] = [];
        let uploadCount: number = 0;
        const fetchMock: BackendMock = stubBackend({
          [`GET ${templateUrl}`]: () => Response.json(withTiles(tiles)),
          'POST /images': () => {
            uploadCount += 1;
            return upload(uploadCount);
          },
          [`POST ${templateUrl}/tiles`]: async (request) => {
            const { image_id }: { image_id: string } = await request.json();
            addedImageIds.push(image_id);
            tiles.push({
              id: `tile-${image_id}`,
              text: null,
              image_url: `https://images.example.com/${image_id}.webp`,
              image_removed: false,
              image_status: 'visible',
              image_moderation_reason: null,
              position: tiles.length,
            });
            return Response.json(withTiles(tiles), { status: 201 });
          },
        });
        return { fetchMock, addedImageIds };
      }

      function dropFiles(files: File[]) {
        const zone: HTMLElement = screen.getByRole('button', {
          name: 'Ajouter une image à la nouvelle tuile',
        });
        const dataTransfer: FileDataTransfer = fileDataTransfer(...files);
        fireEvent.dragEnter(zone, { dataTransfer });
        fireEvent.dragOver(zone, { dataTransfer });
        fireEvent.drop(zone, { dataTransfer });
      }

      function imageUploads(fetchMock: BackendMock): string[] {
        return calledRoutes(fetchMock).filter((route) => route === 'POST /images');
      }

      it('adds one image-only tile per image, in order, and highlights them', async () => {
        const { addedImageIds } = stubBulkBackend([pizza]);
        renderEditor();
        await screen.findByText('1 / 32 tuiles');

        dropFiles([pngFile('a.png'), pngFile('b.png'), pngFile('c.png')]);

        expect(await screen.findByText('3 tuiles ajoutées.')).toBeInTheDocument();
        expect(addedImageIds).toEqual(['img-1', 'img-2', 'img-3']);
        expect(screen.getByText('4 / 32 tuiles')).toBeInTheDocument();
        for (const imageId of ['img-1', 'img-2', 'img-3']) {
          expect(document.querySelector(`[data-tile-id="tile-${imageId}"]`)).toHaveClass(
            'border-primary',
          );
        }
        expect(document.querySelector('[data-tile-id="tile-Pizza"]')).not.toHaveClass(
          'border-primary',
        );
      });

      it('uploads three images at a time, the next one starting when one ends', async () => {
        const answerUpload: (() => void)[] = [];
        const { fetchMock } = stubBulkBackend(
          [],
          (index: number) =>
            new Promise<Response>((resolve) => {
              answerUpload.push(() => resolve(Response.json(imageNumber(index), { status: 201 })));
            }),
        );
        renderEditor();
        await screen.findByText('0 / 32 tuiles');

        dropFiles(['a.png', 'b.png', 'c.png', 'd.png', 'e.png'].map(pngFile));

        await waitFor(() =>
          expect(imageUploads(fetchMock)).toHaveLength(BULK_IMAGE_UPLOAD_CONCURRENCY),
        );
        await act(async () => {
          await new Promise((resolve) => setTimeout(resolve, 0));
        });
        expect(imageUploads(fetchMock)).toHaveLength(BULK_IMAGE_UPLOAD_CONCURRENCY);

        answerUpload[0]();
        await waitFor(() =>
          expect(imageUploads(fetchMock)).toHaveLength(BULK_IMAGE_UPLOAD_CONCURRENCY + 1),
        );

        answerUpload[1]();
        await waitFor(() => expect(imageUploads(fetchMock)).toHaveLength(5));
        answerUpload.slice(2).forEach((answer: () => void) => answer());
        expect(await screen.findByText('5 tuiles ajoutées.')).toBeInTheDocument();
      });

      it('keeps the order of the selection when a later image is uploaded first', async () => {
        const { addedImageIds } = stubBulkBackend([], async (index) => {
          if (index === 1) await new Promise((resolve) => setTimeout(resolve, 50));
          return Response.json(imageNumber(index), { status: 201 });
        });
        renderEditor();
        await screen.findByText('0 / 32 tuiles');

        dropFiles([pngFile('slow.png'), pngFile('fast.png')]);

        expect(await screen.findByText('2 tuiles ajoutées.')).toBeInTheDocument();
        expect(addedImageIds).toEqual(['img-1', 'img-2']);
      });

      it('skips a file of a refused type and adds the others', async () => {
        const { fetchMock } = stubBulkBackend([]);
        renderEditor();
        await screen.findByText('0 / 32 tuiles');

        dropFiles([
          pngFile('a.png'),
          new File(['gif'], 'anim.gif', { type: 'image/gif' }),
          pngFile('b.png'),
        ]);

        expect(await screen.findByText('2 tuiles ajoutées.')).toBeInTheDocument();
        expect(screen.getByText('1 image ignorée :')).toBeInTheDocument();
        expect(
          screen.getByText("anim.gif : Ce fichier n'est pas une image JPEG, PNG ou WebP."),
        ).toBeInTheDocument();
        expect(imageUploads(fetchMock)).toHaveLength(2);
      });

      it('skips the images beyond the free slots without sending them', async () => {
        const thirtyTiles: Tile[] = Array.from({ length: 30 }, (_, index) =>
          makeTile(`Tuile ${index}`, index),
        );
        const { fetchMock } = stubBulkBackend(thirtyTiles);
        renderEditor();
        await screen.findByText('30 / 32 tuiles');

        dropFiles([pngFile('1.png'), pngFile('2.png'), pngFile('3.png'), pngFile('4.png')]);

        expect(await screen.findByText('2 tuiles ajoutées.')).toBeInTheDocument();
        expect(screen.getByText('2 images ignorées :')).toBeInTheDocument();
        expect(
          screen.getByText('3.png : plus de place dans le modèle (32 tuiles au maximum).'),
        ).toBeInTheDocument();
        expect(imageUploads(fetchMock)).toHaveLength(2);
      });

      it('reports a failed upload and still adds the next images', async () => {
        const { addedImageIds } = stubBulkBackend([], (index) =>
          index === 2
            ? errorResponse(413, 'image_too_large', { params: { max_bytes: 10485760 } })
            : Response.json(imageNumber(index), { status: 201 }),
        );
        renderEditor();
        await screen.findByText('0 / 32 tuiles');

        dropFiles([pngFile('a.png'), pngFile('big.png'), pngFile('c.png')]);

        expect(await screen.findByText('2 tuiles ajoutées.')).toBeInTheDocument();
        expect(addedImageIds).toEqual(['img-1', 'img-3']);
        expect(
          screen.getByText(/^big\.png : L'image est trop lourde : 10\sMo au maximum\.$/),
        ).toBeInTheDocument();
      });

      it('picks several files only on the new tile thumbnail', async () => {
        stubBulkBackend([pizzaWithImage]);
        renderEditor();
        await screen.findByText('1 / 32 tuiles');

        expect(fileInputOf('Ajouter une image à la nouvelle tuile')).toHaveAttribute('multiple');
        expect(fileInputOf("Remplacer l'image de Pizza")).not.toHaveAttribute('multiple');
        expect(screen.getByText('Glisser une ou plusieurs images, ou cliquer')).toBeInTheDocument();
      });
    });
  });

  describe('editing safeguards', () => {
    it('shows a tile text error only under its field', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: () =>
          errorResponse(422, 'validation_error', {
            errors: [
              {
                field: 'body.text',
                message: 'String should have at least 1 character',
                code: 'string_too_short',
                params: { min_length: 1 },
              },
            ],
          }),
      });
      renderEditor();
      const tileText: HTMLElement = await screen.findByRole('textbox', {
        name: 'Texte de la tuile 1',
      });

      fireEvent.change(tileText, { target: { value: '   ' } });
      fireEvent.blur(tileText);

      expect(await screen.findByText('Au moins 1 caractère.')).toBeInTheDocument();
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ text: '   ' });
    });

    it('disables the drag and drop of tiles while a tile move is being saved', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(withTiles([pizza, sushi])),
        [`PATCH ${templateUrl}/tiles/${pizza.id}`]: neverAnswers,
      });
      renderEditor();

      fireEvent.click(await screen.findByRole('button', { name: 'Déplacer Pizza après' }));

      await waitFor(() =>
        expect(screen.getByRole('button', { name: 'Déplacer Sushi' })).toHaveAttribute(
          'aria-disabled',
          'true',
        ),
      );
    });

    it('sends the name once when Enter is followed by leaving the field', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}`]: () =>
          Response.json(makeTemplate([tierS, tierA, tierB], 'Crisps')),
      });
      renderEditor();
      const nameField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du modèle',
      });

      fireEvent.change(nameField, { target: { value: 'Crisps' } });
      fireEvent.submit(nameField);
      fireEvent.blur(nameField);

      await screen.findByRole('heading', { name: 'Crisps' });
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`, `PATCH ${templateUrl}`]);
    });

    it('sends the name again when it is validated after a failed save', async () => {
      const consoleError: MockInstance<typeof console.error> = vi
        .spyOn(console, 'error')
        .mockImplementation(() => {});
      let attempts: number = 0;
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}`]: () => {
          attempts += 1;
          return attempts === 1
            ? errorResponse(500, 'internal_error')
            : Response.json(makeTemplate([tierS, tierA, tierB], 'Crisps'));
        },
      });
      renderEditor();
      const nameField: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du modèle',
      });

      fireEvent.change(nameField, { target: { value: 'Crisps' } });
      fireEvent.submit(nameField);
      await screen.findByRole('alert');
      fireEvent.submit(nameField);

      expect(await screen.findByRole('heading', { name: 'Crisps' })).toBeInTheDocument();
      expect(calledRoutes(fetchMock).filter((route) => route.startsWith('PATCH'))).toHaveLength(2);
      consoleError.mockRestore();
    });

    it('shows a field error only under its field', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: () =>
          errorResponse(422, 'validation_error', {
            errors: [
              {
                field: 'body.name',
                message: 'String should have at least 1 character',
                code: 'string_too_short',
                params: { min_length: 1 },
              },
            ],
          }),
      });
      renderEditor();
      const firstTierName: HTMLElement = await screen.findByRole('textbox', {
        name: 'Nom du tier 1',
      });

      fireEvent.change(firstTierName, { target: { value: '   ' } });
      fireEvent.blur(firstTierName);

      expect(await screen.findByText('Au moins 1 caractère.')).toBeInTheDocument();
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    });

    it('disables drag and drop while a move is being saved', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierS.id}`]: neverAnswers,
      });
      renderEditor();
      const dragHandle: HTMLElement = await screen.findByRole('button', { name: 'Déplacer S' });
      expect(dragHandle).toHaveAttribute('aria-disabled', 'false');

      fireEvent.click(screen.getByRole('button', { name: 'Descendre S' }));

      await waitFor(() =>
        expect(screen.getByRole('button', { name: 'Déplacer B' })).toHaveAttribute(
          'aria-disabled',
          'true',
        ),
      );
    });

    it('keeps the pick-up announcement when a tier is picked up with the keyboard', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(chips) });
      renderEditor();
      const dragHandle: HTMLElement = await screen.findByRole('button', { name: 'Déplacer S' });

      fireEvent.keyDown(dragHandle, { code: 'Space', key: ' ' });

      await waitFor(() =>
        expect(document.querySelector('[aria-live="assertive"]')).toHaveTextContent(
          'S saisi, position 1 sur 3.',
        ),
      );
    });
  });

  describe('tier color', () => {
    async function openColorPicker(): Promise<HTMLElement> {
      fireEvent.click(
        await screen.findByRole('button', { name: /^Couleur du tier A, actuellement #/ }),
      );
      return screen.findByRole('dialog');
    }

    it('recolors a tier with a suggested color once the picker is closed', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierA.id}`]: () =>
          Response.json(makeTemplate([tierS, { ...tierA, color: '#4FC3F7' }, tierB])),
      });
      renderEditor();
      const picker: HTMLElement = await openColorPicker();

      fireEvent.click(within(picker).getByRole('button', { name: 'Choisir #4FC3F7' }));
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
      fireEvent.click(within(picker).getByRole('button', { name: 'OK' }));

      await waitFor(() =>
        expect(calledRoutes(fetchMock)).toContain(`PATCH ${templateUrl}/tiers/${tierA.id}`),
      );
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ color: '#4FC3F7' });
    });

    it('recolors a tier with a hex code', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierA.id}`]: () =>
          Response.json(makeTemplate([tierS, { ...tierA, color: '#112233' }, tierB])),
      });
      renderEditor();
      const picker: HTMLElement = await openColorPicker();

      fireEvent.change(within(picker).getByLabelText('Code hexadécimal'), {
        target: { value: '112233' },
      });
      fireEvent.click(within(picker).getByRole('button', { name: 'OK' }));

      await waitFor(() =>
        expect(calledRoutes(fetchMock)).toContain(`PATCH ${templateUrl}/tiers/${tierA.id}`),
      );
      await expect(requestBody(fetchMock, 'PATCH')).resolves.toEqual({ color: '#112233' });
    });

    it('cancels the color change with Escape', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
      });
      renderEditor();
      const picker: HTMLElement = await openColorPicker();

      fireEvent.click(within(picker).getByRole('button', { name: 'Choisir #4FC3F7' }));
      fireEvent.keyDown(picker, { key: 'Escape' });

      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
      expect(
        screen.getByRole('button', { name: /^Couleur du tier A, actuellement #/ }),
      ).toHaveStyle({
        backgroundColor: tierA.color,
      });
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    it('sends nothing when the color did not change', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
      });
      renderEditor();
      const picker: HTMLElement = await openColorPicker();

      fireEvent.click(within(picker).getByRole('button', { name: 'OK' }));

      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
      expect(calledRoutes(fetchMock)).toEqual([`GET ${templateUrl}`]);
    });

    it('restores the color when it cannot be saved', async () => {
      const consoleError: MockInstance<typeof console.error> = vi
        .spyOn(console, 'error')
        .mockImplementation(() => {});
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PATCH ${templateUrl}/tiers/${tierA.id}`]: () => errorResponse(500, 'internal_error'),
      });
      renderEditor();
      const picker: HTMLElement = await openColorPicker();

      fireEvent.click(within(picker).getByRole('button', { name: 'Choisir #4FC3F7' }));
      fireEvent.click(within(picker).getByRole('button', { name: 'OK' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('Erreur interne du serveur');
      await waitFor(() =>
        expect(
          screen.getByRole('button', { name: /^Couleur du tier A, actuellement #/ }),
        ).toHaveStyle({
          backgroundColor: tierA.color,
        }),
      );
      consoleError.mockRestore();
    });

    it('labels the picker in the language of the interface', async () => {
      stubBackend({ [`GET ${templateUrl}`]: () => Response.json(chips) });
      renderEditor();
      const picker: HTMLElement = await openColorPicker();

      expect(
        within(picker).getByRole('slider', { name: 'Saturation et luminosité' }),
      ).toHaveAttribute(
        'aria-valuetext',
        expect.stringMatching(/^Saturation \d+ %, luminosité \d+ %$/),
      );
      expect(within(picker).getByRole('slider', { name: 'Teinte' })).toBeInTheDocument();
      expect(within(picker).getByRole('group', { name: 'Couleurs proposées' })).toBeInTheDocument();
    });
  });

  describe('copies', () => {
    const forksUrl: string = `${templateUrl}/forks-allowed`;

    it('lets the owner allow the copies of the template', async () => {
      const fetchMock: BackendMock = stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PUT ${forksUrl}`]: () => Response.json({ ...chips, forks_allowed: true }),
      });
      renderEditor();
      const checkbox: HTMLElement = await screen.findByRole('checkbox', {
        name: 'Autoriser les copies de ce modèle',
      });
      expect(checkbox).not.toBeChecked();

      fireEvent.click(checkbox);

      await waitFor(() => expect(checkbox).toBeChecked());
      expect(await requestBody(fetchMock, 'PUT')).toEqual({ forks_allowed: true });
      expect(checkbox).toHaveAccessibleDescription(
        "D'autres joueurs peuvent le copier dans leurs modèles tant qu'il est public. Chaque copie vous cite.",
      );
    });

    it('puts the box back when allowing the copies fails', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json(chips),
        [`PUT ${forksUrl}`]: () => errorResponse(500, 'http_error'),
      });
      renderEditor();
      const checkbox: HTMLElement = await screen.findByRole('checkbox', {
        name: 'Autoriser les copies de ce modèle',
      });

      fireEvent.click(checkbox);

      expect(await screen.findByRole('alert')).toBeInTheDocument();
      expect(checkbox).not.toBeChecked();
    });

    it('names the template a copy comes from', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () => Response.json({ ...chips, copied_from: "Chips de l'apéro" }),
      });
      renderEditor();

      expect(await screen.findByText("Copié depuis « Chips de l'apéro »")).toBeInTheDocument();
    });

    it('names no template when the one a copy comes from was removed by moderation', async () => {
      stubBackend({
        [`GET ${templateUrl}`]: () =>
          Response.json({ ...chips, copied_from: null, copied_from_removed_by_moderation: true }),
      });
      renderEditor();

      expect(
        await screen.findByText('Copié depuis un modèle retiré par la modération'),
      ).toBeInTheDocument();
    });
  });
});
