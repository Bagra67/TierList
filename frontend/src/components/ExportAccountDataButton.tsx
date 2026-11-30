import { Download } from 'lucide-react';
import { useId } from 'react';
import { useTranslation } from 'react-i18next';

import { useExportAccountData } from '../api/auth';
import { downloadFile } from '../browser/downloadFile';
import { translateError } from '../errors/apiError';
import { ErrorMessage } from './ErrorMessage';
import { today } from './localDays';
import { Button } from './ui/button';

export function ExportAccountDataButton() {
  const exportMutation = useExportAccountData();
  const hintId: string = useId();
  const { t } = useTranslation();

  function handleClick(): void {
    exportMutation.mutate(undefined, {
      onSuccess: (file: Blob) =>
        downloadFile(t('account.export.filename', { date: today() }), file),
    });
  }

  return (
    <div className="flex w-full flex-col items-start gap-1.5">
      <Button
        type="button"
        variant="outline"
        disabled={exportMutation.isPending}
        aria-describedby={hintId}
        onClick={handleClick}
      >
        <Download aria-hidden="true" />
        {exportMutation.isPending ? t('account.export.downloading') : t('account.export.download')}
      </Button>
      <p id={hintId} className="text-xs text-muted-foreground">
        {t('account.export.hint')}
      </p>
      {exportMutation.isSuccess && <p role="status">{t('account.export.downloaded')}</p>}
      {exportMutation.isError && (
        <ErrorMessage>{translateError(t, exportMutation.error)}</ErrorMessage>
      )}
    </div>
  );
}
