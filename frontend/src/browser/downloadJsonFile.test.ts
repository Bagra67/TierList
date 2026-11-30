import { afterEach, describe, expect, it, vi } from 'vitest';

import { downloadJsonFile } from './downloadJsonFile';

describe('downloadJsonFile', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('saves the content as an indented JSON file and frees its address', async () => {
    const createObjectURL = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:export');
    const revokeObjectURL = vi.spyOn(URL, 'revokeObjectURL');
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});

    downloadJsonFile('tierlist-data.json', { name: 'Alice' });

    const blob: Blob = createObjectURL.mock.calls[0][0] as Blob;
    expect(blob.type).toBe('application/json');
    expect(await blob.text()).toBe('{\n  "name": "Alice"\n}');
    const link: HTMLAnchorElement = click.mock.contexts[0] as HTMLAnchorElement;
    expect(link.download).toBe('tierlist-data.json');
    expect(link.href).toBe('blob:export');
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:export');
  });
});
