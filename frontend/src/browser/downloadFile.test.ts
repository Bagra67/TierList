import { afterEach, describe, expect, it, vi } from 'vitest';

import { downloadFile } from './downloadFile';

describe('downloadFile', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('saves the file under the given name and frees its address', () => {
    const file: Blob = new Blob(['{}'], { type: 'application/json' });
    const createObjectURL = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:export');
    const revokeObjectURL = vi.spyOn(URL, 'revokeObjectURL');
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});

    downloadFile('tierlist-data.json', file);

    expect(createObjectURL).toHaveBeenCalledWith(file);
    const link: HTMLAnchorElement = click.mock.contexts[0] as HTMLAnchorElement;
    expect(link.download).toBe('tierlist-data.json');
    expect(link.href).toBe('blob:export');
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:export');
  });
});
