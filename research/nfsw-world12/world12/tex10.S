/* SPDX-License-Identifier: GPL-3.0-or-later
 * Native D3D9 managed texture retention, specific to Madeira OG 225.
 * This module is position-independent, no pointer from the guest is retained.
 * Only the high 32 bits of the process's 4 GiB-aligned WOW64 window identify it.
 * A subsequent ordinary D3D9 handshake in a reused window revokes that tag.
 */
.text
.p2align 4
.globl tex10_init
tex10_init:
    cbz x0, .Lpass
    ldr x8, [x0]
    mov x9, #0xc97b
    movk x9, #0x0a2b, lsl #16
    movk x9, #0x2977, lsl #32
    movk x9, #0xf493, lsl #48
    cmp x8, x9
    b.ne .Lpass
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov x19, x0
    ldr x20, [x19, #8]
    bl receiver
    lsr x10, x19, #32
    cbz x10, .Lret
    adrp x8, tag
    add x8, x8, :lo12:tag
    cbnz w0, .Lrevoke
    ldr w9, [x19, #28]
    cbnz w9, .Lrevoke
    ldr x9, [x19, #8]
    ldr x11, [x19]
    cmp x9, x11
    b.ne .Lrevoke
    ldr x9, [x19, #16]        // version 1, ptr size 4
    mov x11, #1
    movk x11, #4, lsl #32
    cmp x9, x11
    b.ne .Lrevoke
    ldr w9, [x19, #24]
    cmp w9, #324
    b.ne .Lrevoke
    mov x9, #0x3031
    movk x9, #0x4442, lsl #16
    movk x9, #0x4e46, lsl #32
    movk x9, #0x4151, lsl #48     // NF10_QUERY
    cmp x20, x9
    b.eq .Lknown
    movk x9, #0x4351, lsl #48     // NF12_QUERY, with texture mode
    cmp x20, x9
    b.ne .Lrevoke
.Lknown:
    eor x9, x20, #0x0010000000000000    // NF10_ACK or NF12_ACK
    stlr x10, [x8]
    str x9, [x19, #8]
    b .Lret
.Lrevoke:
    ldxr x9, [x8]
    cmp x9, x10
    b.ne .Lcancel
    stlxr w11, xzr, [x8]
    cbnz w11, .Lrevoke
    b .Lret
.Lcancel:
    clrex
.Lret:
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret
.Lpass:
    b receiver

/* MTLD3D9Texture::noteLevelUploaded, after stock pool, lifetime, completeness,
 * smallMirrorRetentionEnabled(), sole-copy and <=256 KiB gates. Change only
 * the bound supplied to the original atomic reservation loop. Size is in x21,
 * current retainedMirrorBytes in x11, texture in x19. No caller stack use.
 * The existing code does not consume condition flags after this instruction
 * (the next cmp writes them) or x9/x10 (both overwritten on all uses).
 */
.org 0x100
.globl tex10_budget
tex10_budget:
    mov w8, #0x02000000
    ldr w9, [x19, #0x90]        // m_mirror_download_count
    cbz w9, .Lresume
    adrp x9, tag
    add x9, x9, :lo12:tag
    ldar x9, [x9]
    cbz x9, .Lresume
    ldr x10, [x19, #0x60]       // m_mirrorBacking from guest_alloc
    cmp x9, x10, lsr #32
    b.ne .Lresume
    mov w8, #0x05000000         // 80 MiB total, including the cold budget
.Lresume:
    b resume
