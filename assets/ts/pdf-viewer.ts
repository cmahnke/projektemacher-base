import PDFObject from 'pdfobject';

interface PDFViewerParams {
  [key: string]: unknown;
  pdfOpenParams?: {
    navpanes?: number;
    toolbar?: number;
    statusbar?: number;
    scrollbar?: number;
    view?: string;
    [key: string]: unknown;
  };
  PDFJS_URL?: string;
}

const pdfViewerDefaults = {
  pdfOpenParams: {
    navpanes: 1,
    toolbar: 1,
    statusbar: 1,
    scrollbar: 1,
    view: 'FitH',
  },
  // pdf.js fallback for mobile browsers: PDFObject renders the bundled
  // viewer (static/pdfjs/web/viewer.html, built by scripts/pdfjs.sh) when
  // its UA sniff reports no native inline PDF support. Desktop browsers
  // keep the native embed. Pass a falsy PDFJS_URL to disable the fallback
  // (then the fallbackLink shows instead).
  PDFJS_URL: '/pdfjs/web/viewer.html',
};

window.addPDFViewer = function (elemId: string, url: string, options?: Partial<PDFViewerParams>): unknown {
  const merged = {
    ...pdfViewerDefaults,
    ...options,
    pdfOpenParams: {
      ...pdfViewerDefaults.pdfOpenParams,
      ...(options?.pdfOpenParams ?? {}),
    },
  };

  return PDFObject.embed(url, elemId, merged);
};
