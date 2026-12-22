package main

import (
	"fmt"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

func main() {
	tmp := `C:\Windows\Temp\`
	ifm := tmp + `ifm`
	os.MkdirAll(ifm, 0755)

	c := exec.Command(`C:\Windows\System32\ntdsutil.exe`, "activate instance ntds", "ifm", "create full "+ifm, "quit", "quit")
	out, err := c.CombinedOutput()
	logTxt := string(out) + "\nERR: " + errString(err) + "\n"
	os.WriteFile(tmp+`ifm_log.txt`, []byte(logTxt), 0644)

	var sb strings.Builder
	filepath.WalkDir(ifm, func(p string, d fs.DirEntry, e error) error {
		if e != nil {
			sb.WriteString("ERR " + p + " " + e.Error() + "\n")
			return nil
		}
		info, _ := d.Info()
		if info != nil {
			sb.WriteString(fmt.Sprintf("%s %d\n", p, info.Size()))
		}
		return nil
	})
	sb.WriteString("TIME " + time.Now().Format(time.RFC3339) + "\n")
	os.WriteFile(tmp+`ifm_done.txt`, []byte(sb.String()), 0644)
}

func errString(err error) string {
	if err == nil {
		return "nil"
	}
	return err.Error()
}
