import { useId, useRef, useState } from 'react';
import { styled } from '@mui/material/styles';
import Button from '@mui/material/Button';
import Typography from '@mui/material/Typography';
import Box from '@mui/material/Box';
import Alert from '@mui/material/Alert';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';


const VisuallyHiddenInput = styled('input')({
    clip: 'rect(0 0 0 0)',
    clipPath: 'inset(50%)',
    height: 1,
    overflow: 'hidden',
    position: 'absolute',
    bottom: 0,
    left: 0,
    whiteSpace: 'nowrap',
    width: 1,
});


const FileUpload = ({
    uploadApiEndpoint,
    token,
    csrfToken,
    direction = 'ltr',
    uploadLabel = 'Upload File',
    removeLabel = 'Remove File',
    uploadingLabel = 'Uploading...',
    uploadErrorMessage = 'File upload failed.',
    helperText = '',
    onUploadSuccess,
    onUploadError,
}) => {
    const [isUploading, setIsUploading] = useState(false);
    const [uploadedFileName, setUploadedFileName] = useState('');
    const [uploadError, setUploadError] = useState('');
    const inputRef = useRef(null);
    const helperTextId = useId();

    const uploadFile = (selectedFile) => {
        if (!selectedFile || !uploadApiEndpoint) {
            return;
        }

        setIsUploading(true);
        setUploadError('');

        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('token', token);

        fetch(uploadApiEndpoint, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrfToken,
            },
            body: formData,
        })
            .then(async (response) => {
                const data = await response.json();
                if (!response.ok) {
                    throw new Error(data.error || uploadErrorMessage);
                }
                return data;
            })
            .then((data) => {
                setUploadedFileName(data.file_name || selectedFile.name);
                if (onUploadSuccess) {
                    onUploadSuccess(data);
                }
            })
            .catch((error) => {
                setUploadError(error.message || uploadErrorMessage);
                if (onUploadError) {
                    onUploadError(error);
                }
            })
            .finally(() => {
                setIsUploading(false);
            });
    };

    const clearUploadedFile = () => {
        setUploadedFileName('');
        setUploadError('');
        if (onUploadSuccess) {
            onUploadSuccess({ file_path: null, file_name: null });
        }
        inputRef.current?.focus(); // The Remove button that had focus is gone.
    };

    const handleFileChange = (event) => {
        const selectedFile = event.target.files?.[0];
        if (!selectedFile) {
            return;
        }
        uploadFile(selectedFile);
        event.target.value = '';
    };

    return (
        <Box>
            <Button
                component="label"
                role={undefined}
                variant="outlined"
                tabIndex={-1}
                startIcon={<CloudUploadIcon sx={{ marginLeft: direction === 'rtl' ? 1 : 0 }} />}
                disabled={isUploading}
                sx={{
                    textAlign: direction === 'rtl' ? 'right' : 'left',
                    color: 'primary.main',
                    '&:focus-within': { outline: '2px solid', outlineColor: 'primary.main', outlineOffset: 2 },
                }}
                dir={direction}
            >
                {isUploading ? uploadingLabel : uploadLabel}
                <VisuallyHiddenInput
                    ref={inputRef}
                    type="file"
                    onChange={handleFileChange}
                    aria-describedby={helperText ? helperTextId : undefined}
                />
            </Button>

            {helperText && (
                <Typography id={helperTextId} variant="body2" sx={{ mt: 1, color: 'text.secondary' }}>
                    {helperText}
                </Typography>
            )}

            <Typography role="status" sx={{ mt: uploadedFileName ? 1.5 : 0, color: 'text.secondary' }}>
                {uploadedFileName}
            </Typography>
            {uploadedFileName && (
                <Button variant="text" onClick={clearUploadedFile} sx={{ px: 0, mt: 0.5, color: 'primary.main' }}>
                    {removeLabel}
                </Button>
            )}

            {uploadError && (
                <Alert severity="error" sx={{ mt: 1.5 }}>
                    <Typography>{uploadError}</Typography>
                </Alert>
            )}
        </Box>
    );
};


export default FileUpload;
