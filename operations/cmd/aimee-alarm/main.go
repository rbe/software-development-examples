// aimee-alarm looks at Aimee from outside, as a visitor does, and tells a human when something is wrong.
// It runs on another computer than Aimee, because a server that is down cannot say so.
package main

import (
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

const patience = 10 * time.Second // for each question

func main() {
	address, phone := os.Getenv("AIMEE_ADDRESS"), os.Getenv("AIMEE_ALARM_TO")
	every, err := time.ParseDuration(cmp.Or(os.Getenv("AIMEE_INTERVAL"), "30s"))
	if address == "" || phone == "" || err != nil || every <= 0 {
		log.Fatal("Needed: AIMEE_ADDRESS, the address of Aimee, and AIMEE_ALARM_TO, the address for messages. AIMEE_INTERVAL is a time such as 30s")
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
	defer stop()
	client := visitor(os.Getenv("AIMEE_THROUGH"))
	desk := newDesk(func(m message) error { return tell(ctx, phone, m) })
	clock := time.NewTicker(every)
	defer clock.Stop()
	for {
		now := see(ctx, client, address)
		if ctx.Err() != nil {
			return
		}
		if err := remember("looks.tsv", now); err != nil {
			log.Println("Not written:", err)
		}
		desk.take(now)
		select {
		case <-ctx.Done():
			return
		case <-clock.C:
		}
	}
}

// visitor returns a client that opens a new connection every time, as a new visitor does.
// With through, such as 127.0.0.1:8443, all connections go there. Only the rehearsal needs that.
func visitor(through string) *http.Client {
	dialer := net.Dialer{}
	return &http.Client{Timeout: patience, Transport: &http.Transport{
		DisableKeepAlives: true,
		DialContext: func(ctx context.Context, network, address string) (net.Conn, error) {
			return dialer.DialContext(ctx, network, cmp.Or(through, address))
		},
	}}
}

// see looks once: from outside, at the numbers, and at the folder with the copies.
func see(ctx context.Context, client *http.Client, address string) look {
	now := look{when: time.Now()}
	now.ends, now.problem = visit(ctx, client, address)
	if command := os.Getenv("AIMEE_NUMBERS"); command != "" {
		now.numbers = fetch(ctx, command)
	}
	files, _ := filepath.Glob(filepath.Join(cmp.Or(os.Getenv("AIMEE_BACKUPS"), "backups"), "aimee-*.db"))
	for _, file := range files {
		if info, err := os.Stat(file); err == nil && info.ModTime().After(now.copied) {
			now.copied = info.ModTime()
		}
	}
	return now
}

// visit asks Aimee how it is. A problem is described for a human.
func visit(ctx context.Context, client *http.Client, address string) (ends time.Time, problem string) {
	request, err := http.NewRequestWithContext(ctx, http.MethodGet, address+"/health", nil)
	if err != nil {
		return ends, err.Error()
	}
	answer, err := client.Do(request)
	var problemOf *url.Error
	if errors.As(err, &problemOf) {
		if problemOf.Timeout() {
			return ends, "no answer in " + patience.String()
		}
		return ends, problemOf.Err.Error()
	}
	if err != nil {
		return ends, err.Error()
	}
	defer answer.Body.Close()
	if answer.TLS != nil {
		ends = answer.TLS.PeerCertificates[0].NotAfter
	}
	var found struct{ Well bool }
	if err := json.NewDecoder(io.LimitReader(answer.Body, 1000)).Decode(&found); err != nil || !found.Well {
		return ends, "status " + strconv.Itoa(answer.StatusCode)
	}
	return ends, ""
}

// fetch runs the command that prints the numbers, and reads their lines: name{labels} value.
func fetch(ctx context.Context, command string) map[string]float64 {
	ctx, cancel := context.WithTimeout(ctx, patience)
	defer cancel()
	text, err := exec.CommandContext(ctx, "sh", "-c", command).Output()
	if err != nil {
		return nil
	}
	return parse(string(text))
}

func parse(text string) map[string]float64 {
	numbers := map[string]float64{}
	for line := range strings.Lines(text) {
		line = strings.TrimSpace(line)
		place := strings.LastIndex(line, " ") // a label may have spaces too
		if place < 0 || strings.HasPrefix(line, "#") {
			continue
		}
		if value, err := strconv.ParseFloat(line[place+1:], 64); err == nil {
			numbers[line[:place]] = value
		}
	}
	return numbers
}

// tell sends a message to the telephone: the text as the body, the rest in the header.
func tell(ctx context.Context, phone string, m message) error {
	ctx, cancel := context.WithTimeout(ctx, patience)
	defer cancel()
	request, err := http.NewRequestWithContext(ctx, http.MethodPost, phone, strings.NewReader(m.text))
	if err != nil {
		return err
	}
	request.Header.Set("Title", m.title)
	request.Header.Set("Priority", map[bool]string{true: "urgent", false: "default"}[m.wake])
	answer, err := http.DefaultClient.Do(request)
	if err != nil {
		log.Println("The message does not get through:", err)
		return err
	}
	answer.Body.Close()
	if answer.StatusCode != http.StatusOK {
		log.Println("The message does not get through: status", answer.StatusCode)
		return errors.New(answer.Status)
	}
	return nil
}

// remember writes one line for operations/report.py: when, and whether it was good.
func remember(path string, now look) error {
	file, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
	if err != nil {
		return err
	}
	_, err = fmt.Fprintf(file, "%s\t%s\n", now.when.Format(time.RFC3339), cmp.Or(strings.Join(strings.Fields(now.problem), " "), "good"))
	return errors.Join(err, file.Close())
}
