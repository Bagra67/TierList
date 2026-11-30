const JSON_MEDIA_TYPE = 'application/json';
const JSON_INDENT = 2;

export function downloadJsonFile(filename: string, content: unknown): void {
  const blob: Blob = new Blob([JSON.stringify(content, null, JSON_INDENT)], {
    type: JSON_MEDIA_TYPE,
  });
  const url: string = URL.createObjectURL(blob);
  const link: HTMLAnchorElement = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
