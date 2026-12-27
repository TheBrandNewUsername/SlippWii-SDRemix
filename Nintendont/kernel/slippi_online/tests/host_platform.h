/* Test controls for host_platform.c. */
#ifndef HOST_PLATFORM_H
#define HOST_PLATFORM_H

#include "global.h"

void test_set_time_us(u64 us);
void test_advance_us(u64 us);
void test_log_echo(int on);
const char *test_last_log(void);
/* The disc so_disc_read reads (NULL: none). */
void test_set_disc(const u8 *disc, u32 len);
/* The files under /slippwii/logs are kept in memory: one's bytes (NULL: no such file), and all gone */
const char *test_log_file(const char *path, u32 *len);
void test_log_files_reset(void);
extern int host_diag_log;	/* what so_diag_log_setting says */
extern int host_sd_remix;	/* what so_sd_remix says */
extern int host_remix_codes;	/* what so_remix_codes says */
extern struct HostFile { const char *path; const u8 *data; u32 len; } host_files[2];	/* what so_read_file reads instead of the disk */
extern const char *host_dirs[2];	/* the folders so_list_dir finds, a file "MnMaAll.usd" in each */
extern char host_opened[64];	/* the last path so_file_open was asked for */
extern int host_log_files_fail;	/* writes there fail (no card) */

#endif
