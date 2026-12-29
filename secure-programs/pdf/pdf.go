// Package pdf reads the text of PDF files. Nobody else in Aimee knows which
// library does the work.
package pdf

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"time"

	"github.com/klippa-app/go-pdfium"
	pdferrors "github.com/klippa-app/go-pdfium/errors"
	"github.com/klippa-app/go-pdfium/requests"
	"github.com/klippa-app/go-pdfium/webassembly"
	"github.com/tetratelabs/wazero"
	"github.com/tetratelabs/wazero/api"
	"github.com/tetratelabs/wazero/experimental"
)

var (
	ErrDamaged = errors.New("not a PDF file, or damaged")
	ErrLocked  = errors.New("needs a password")
	ErrNoText  = errors.New("no text in it, perhaps a scan")
)

const (
	longest = time.Minute
	memory  = 256 << 20 // 256 MiB
	block   = 64 << 10  // WebAssembly counts memory in blocks of 64 KiB
)

// The second PDF in the same run need not wait for the start again.
var cache = wazero.NewCompilationCache()

// Text returns the text of all pages, line by line.
func Text(data []byte) (string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), longest)
	defer cancel()
	library, err := start(ctx)
	if err != nil {
		return "", fmt.Errorf("the PDF library does not start: %w", err)
	}
	defer library.Close()

	text, err := read(library, data)
	switch {
	case ctx.Err() != nil:
		return "", fmt.Errorf("not finished after %v", longest)
	case errors.Is(err, pdferrors.ErrPassword):
		return "", ErrLocked
	case errors.Is(err, pdferrors.ErrFormat):
		return "", ErrDamaged
	case err != nil: // the rest of the message is about its inside
		reason, _, _ := strings.Cut(err.Error(), "\n")
		return "", fmt.Errorf("the PDF library gave up: %s", reason)
	case text == "":
		return "", ErrNoText
	}
	return text, nil
}

// start runs PDFium behind a fence: no files, no network, little memory.
func start(ctx context.Context) (pdfium.Pool, error) {
	return webassembly.Init(webassembly.Config{
		Context:  ctx,
		MaxTotal: 1,
		FSConfig: wazero.NewFSConfig(), // without this line it sees the whole disk
		RuntimeConfig: wazero.NewRuntimeConfig().
			WithCoreFeatures(api.CoreFeaturesV2 |
				experimental.CoreFeaturesExceptionHandling).
			WithCompilationCache(cache).
			WithMemoryLimitPages(memory / block).
			WithCloseOnContextDone(true),
	})
}

func read(library pdfium.Pool, data []byte) (string, error) {
	worker, err := library.GetInstance(longest)
	if err != nil {
		return "", err
	}
	defer worker.Close()
	file, err := worker.OpenDocument(&requests.OpenDocument{File: &data})
	if err != nil {
		return "", err
	}
	pages, err := worker.FPDF_GetPageCount(&requests.FPDF_GetPageCount{Document: file.Document})
	if err != nil {
		return "", err
	}
	var all strings.Builder
	for i := range pages.PageCount {
		page := requests.Page{ByIndex: &requests.PageByIndex{Document: file.Document, Index: i}}
		found, err := worker.GetPageText(&requests.GetPageText{Page: page})
		if err != nil {
			return "", fmt.Errorf("page %d: %w", i+1, err)
		}
		for line := range strings.Lines(found.Text) {
			all.WriteString(strings.TrimSpace(line) + "\n")
		}
	}
	return strings.TrimSpace(all.String()), nil
}
