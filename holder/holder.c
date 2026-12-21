/*
 * holder.c — a C stand-in for the hold-open controller of a school fire door.
 *
 * There is no hardware in this sample. This program plays the controller,
 * the door magnet and the line from the fire panel. The controller holds
 * the corridor door open on its magnet only while the panel is heard and
 * calm: the moment the alarm sounds, or the panel goes quiet, it lets the
 * door go, and it refuses to hold it open again until both are back to
 * normal. "alarm", "reset", "lost" and "back" stand in for the panel.
 * It reports every 0.3 s.
 *
 *   in:  hold | release | alarm | reset | lost | back
 *   out: {"event":"fire alarm: magnet released, door closing"}
 *        {"held":false,"alarm":true,"panel":true}
 *
 * Build: cc -O2 -o holder holder.c
 */
#include <stdio.h>
#include <string.h>
#include <sys/select.h>

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    /* Unbuffered: a second command already sent must stay visible to select(). */
    setvbuf(stdin, NULL, _IONBF, 0);
    int held = 0, alarm = 0, panel = 1;
    char line[32];
    for (;;) {
        fd_set fds;
        FD_ZERO(&fds);
        FD_SET(0, &fds);
        struct timeval tv = { 0, 300000 };
        if (select(1, &fds, NULL, NULL, &tv) > 0) {
            if (!fgets(line, sizeof line, stdin)) return 0;
            if (strncmp(line, "hold", 4) == 0) {
                if (alarm) {
                    printf("{\"event\":\"refused: fire alarm active · the door stays released\"}\n");
                } else if (!panel) {
                    printf("{\"event\":\"refused: no signal from the fire panel · the door stays released\"}\n");
                } else if (!held) {
                    held = 1;
                    printf("{\"event\":\"door held open on its magnet\"}\n");
                }
            } else if (strncmp(line, "release", 7) == 0) {
                if (held) {
                    held = 0;
                    printf("{\"event\":\"door released by hand\"}\n");
                }
            } else if (strncmp(line, "alarm", 5) == 0) {
                alarm = 1;
                if (held) {
                    held = 0;
                    printf("{\"event\":\"fire alarm: magnet released, door closing\"}\n");
                } else {
                    printf("{\"event\":\"fire alarm: the door is already closed\"}\n");
                }
            } else if (strncmp(line, "reset", 5) == 0) {
                if (alarm) {
                    alarm = 0;
                    printf("{\"event\":\"fire alarm reset\"}\n");
                }
            } else if (strncmp(line, "lost", 4) == 0) {
                if (panel) {
                    panel = 0;
                    /* A silent panel is treated like an alarm: it cannot tell us there is none. */
                    if (held) {
                        held = 0;
                        printf("{\"event\":\"fire panel signal lost: magnet released, door closing\"}\n");
                    } else {
                        printf("{\"event\":\"fire panel signal lost\"}\n");
                    }
                }
            } else if (strncmp(line, "back", 4) == 0) {
                if (!panel) {
                    panel = 1;
                    printf("{\"event\":\"fire panel signal back\"}\n");
                }
            }
        }
        printf("{\"held\":%s,\"alarm\":%s,\"panel\":%s}\n",
               held ? "true" : "false", alarm ? "true" : "false", panel ? "true" : "false");
    }
}
