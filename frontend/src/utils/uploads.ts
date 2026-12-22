export const extensions = ['.pdf', '.docx', '.txt', '.csv', '.xlsx']

export function fileError(file: File) {
  const name = file.name.toLowerCase()
  if (!extensions.some((ext) => name.length > ext.length && name.endsWith(ext))) {
    return 'Unsupported file type. Choose a PDF, DOCX, TXT, CSV or XLSX file.'
  }
  return file.size ? '' : 'Choose a file that is not empty.'
}
