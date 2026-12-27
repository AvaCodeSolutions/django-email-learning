import render, { useAppContext } from "../../src/render";

import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import WorkspacePremiumIcon from '@mui/icons-material/WorkspacePremium';
import Grid from "@mui/material/Grid";
import Stack from "@mui/material/Stack";
import { alpha } from "@mui/material/styles";
import { Alert } from "@mui/material";
import { sanitizeImageUrl } from "../../src/sanitizeUrl.js";


const Certificate = () => {
    const { errorMessage } = useAppContext();
    return (<main>{ errorMessage ? <Alert severity="error" sx={{ maxWidth: 800, margin: '20px auto' }}>
       <Box component="h1" sx={{ m: 0, font: 'inherit' }}>{errorMessage}</Box>
    </Alert> : <CertificateContent /> }</main>);
}

const CertificateContent = () => {
    const { localeMessages, name, issueDate, certificateNumber, customFields = [], organizationName, qrcodeUrl: rawQrcodeUrl, logoUrl: rawLogoUrl } = useAppContext();
    const qrcodeUrl = sanitizeImageUrl(rawQrcodeUrl);
    const logoUrl = sanitizeImageUrl(rawLogoUrl);

    return (
        // Focusable, so a certificate wider than the screen can be scrolled with the keyboard.
        <Box
            role="group"
            aria-label={localeMessages['title']}
            tabIndex={0}
            sx={{
                p: { xs: 1, sm: 2, md: 4},
                '@media print': {
                    '@page': {
                        size: 'A4 landscape',
                        margin: 0,
                    },
                    p: 0,
                },
                width: '100%',
                boxSizing: 'border-box',
                display: 'flex',
                justifyContent: { xs: 'flex-start', md: 'center' },
                overflowX: 'auto',
                overflowY: 'hidden',
                WebkitOverflowScrolling: 'touch',
            }}
        >
            <Paper
                elevation={2}
                sx={(theme) => ({
                    flex: '0 0 auto',
                    padding: '10mm',
                    width: '277mm',
                    height: '190mm',
                    borderRadius: 3,
                    position: 'relative',
                    backgroundImage: (() => {
                        const band = alpha(theme.palette.primary.main, 0.22);
                        const glow = alpha(theme.palette.secondary.main, 0.35);
                        const baseStart = alpha(theme.palette.secondary.main, 0.88);
                        const baseEnd = alpha(theme.palette.primary.main, 0.88);
                        const hatch = alpha(theme.palette.common.white, 0.05);
                        return [
                            `linear-gradient(15deg, transparent 0 35%, ${band} 35% 41%, transparent 41% 100%)`,
                            `linear-gradient(-28deg, transparent 0 55%, ${band} 55% 61%, transparent 61% 100%)`,
                            `radial-gradient(circle at 10% 10%, ${glow} 0%, transparent 55%)`,
                            `radial-gradient(circle at 90% 90%, ${glow} 0%, transparent 55%)`,
                            `repeating-linear-gradient(45deg, ${hatch} 0 1px, transparent 1px 12px)`,
                            `repeating-linear-gradient(-45deg, ${hatch} 0 1px, transparent 1px 12px)`,
                            `linear-gradient(135deg, ${baseStart} 0%, ${baseEnd} 100%)`,
                        ].join(", ");
                    })(),
                    backgroundColor: alpha(theme.palette.common.white, 0.3),
                    backgroundBlendMode: 'screen, screen, soft-light, soft-light, overlay, overlay, normal',
                    overflow: 'hidden',
                    shadowColor: 'rgba(0, 0, 0, 0.5)',
                    // Optional: Force page breaks if you have multiple pages
                    pageBreakAfter: 'always',
                })}
            ><Paper
                elevation={0}
                sx={{
                    padding: "1mm",
                    borderRadius: 2,
                    boxSizing: 'border-box',
                    width: '100%',
                    height: '100%',
                }}><Paper
                elevation={0}
                sx={(theme) => ({
                    width: '100%',
                    height: '100%',
                    display: 'flex',
                    borderRadius: 2,
                    border: `2px solid ${alpha(theme.palette.secondary.main, 0.5)}`,
                    position: 'relative',
                    backgroundImage: (() => {
                        const fade = alpha(theme.palette.secondary.main, 0.02);
                        return [
                            `repeating-linear-gradient(135deg, ${fade} 0 1px, transparent 2px 6px)`,
                        ].join(", ");
                    })(),
                    backgroundColor: alpha(theme.palette.common.white, 0.95),
                    boxShadow: `inset 0 0 0 1px ${alpha(theme.palette.common.black, 0.04)}`,
                    '&::before': {
                        content: '""',
                        position: 'absolute',
                        top: 16,
                        left: 16,
                        right: 16,
                        height: 6,
                        borderRadius: 999,
                        background: `linear-gradient(90deg, ${theme.palette.secondary.main} 0%, ${theme.palette.primary.main} 100%)`,
                        opacity: 0.25,
                    },
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    padding: 8,
                    boxSizing: 'border-box',
                    color: alpha(theme.palette.common.black, 0.88),
                    '& .MuiTypography-root': {
                        color: alpha(theme.palette.common.black, 0.88),
                    },
                })}
            >
                {/* The sheet is a fixed physical size, so the footer is pinned to the bottom of
                    it and this box absorbs whatever sits above - the custom fields, a long name -
                    by giving up its own slack rather than pushing the logo and QR past the border. */}
                <Box
                    sx={{
                        flex: 1,
                        minHeight: 0,
                        width: '100%',
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                    }}
                >
                <WorkspacePremiumIcon sx={(theme) => ({ fontSize: 86, color: theme.palette.primary.main, mb: 2 })} />
                <Typography
                    variant="h1"
                    gutterBottom
                    sx={(theme) => ({
                        // Fixed size/font regardless of the app's global heading
                        // styles — this is a fixed-physical-size printable
                        // certificate (A4 landscape), not a fluid web page, so
                        // it can't use the viewport-relative clamp() sizing or
                        // display font used elsewhere.
                        fontFamily: theme.typography.fontFamily,
                        fontSize: '2rem',
                        fontWeight: 600,
                        lineHeight: 1.2,
                        letterSpacing: '0.04em',
                        textTransform: 'uppercase',
                    })}
                >
                    {localeMessages['title']}
                </Typography>
                <Typography
                    variant="h3"
                    component="div"
                    align="center"
                    sx={(theme) => ({
                        fontFamily: theme.typography.fontFamily,
                        fontSize: '1.25rem',
                        lineHeight: 1.4,
                        mt: 4,
                        fontWeight: 500,
                        maxWidth: '80%',
                    })}
                >
                    {(() => {
                        const description = localeMessages['description'];
                        const index = description.indexOf(name);
                        if (index === -1) {
                            return description;
                        }
                        const before = description.slice(0, index);
                        const after = description.slice(index + name.length);
                        return (
                            <>
                                {before}
                                <Box component="div" sx={{ fontSize: '2em', padding: '0.5em', fontWeight: 700 }}>
                                    {name}
                                </Box>
                                {after}
                            </>
                        );
                    })()}
                </Typography>
                {customFields.length > 0 && (
                    <Stack
                        direction="row"
                        spacing={5}
                        sx={{ mt: 3, justifyContent: 'center', flexWrap: 'wrap', rowGap: 1.5 }}
                    >
                        {customFields.map((field, index) => (
                            <Box key={index} sx={{ textAlign: 'center' }}>
                                <Typography
                                    variant="caption"
                                    component="div"
                                    sx={{ textTransform: 'uppercase', letterSpacing: '0.08em', opacity: 0.7 }}
                                >
                                    {field.label}
                                </Typography>
                                <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                    {field.value}
                                </Typography>
                            </Box>
                        ))}
                    </Stack>
                )}
                </Box>
                <Grid container spacing={2} sx={{ pt: 2, mt: 4, flexShrink: 0, width: '100%', minHeight: '100px', alignItems: 'flex-end' }}>
                    <Grid size={4} sx={{ textAlign: 'center' }} >
                        <Typography variant="body2">
                            { logoUrl && <><img src={logoUrl} alt="Organization Logo" style={{ width: 80, height: 80, objectFit: 'contain' }} /><br /></> }
                            <b>{organizationName}</b><br />
                            {localeMessages['issue_date']}: {issueDate}
                        </Typography>
                    </Grid>
                    <Grid size={4} sx={{ textAlign: 'center' }} >
                    </Grid>
                    <Grid size={4} sx={{ textAlign: 'center' }} >
                        <Typography variant="body2">
                            <img src={qrcodeUrl} alt="QR Code" style={{ width: 80, height: 80 }} />
                            <br />
                            {localeMessages['certificate_number']}:<br />{certificateNumber}
                        </Typography>
                    </Grid>
                </Grid>
            </Paper>
            </Paper>
        </Paper>
        </Box>
    )
}


export { Certificate };

render({children: <Certificate />});
