export function downloadFile(filename: string, file: Blob): void {
  const url: string = URL.createObjectURL(file);
  const link: HTMLAnchorElement = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
