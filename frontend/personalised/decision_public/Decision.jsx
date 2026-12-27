import render, { useAppContext } from '../../src/render.jsx';
import { useState } from 'react';
import Layout from '../../public/components/Layout.jsx';
import { sanitizeEndpointUrl } from '../../src/sanitizeUrl.js';
import { useFocusWhen } from '../../src/useFocusWhen.js';
import {
	Alert,
	Box,
	Button,
	FormControl,
	FormControlLabel,
	Radio,
	RadioGroup,
	Typography,
} from '@mui/material';


const Decision = () => {
	const {
		localeMessages,
		token,
		csrfToken,
		apiEndpoint: rawApiEndpoint,
		errorMessage,
		decision,
		ref,
		direction,
		contentLanguage,
	} = useAppContext();

	const apiEndpoint = sanitizeEndpointUrl(rawApiEndpoint);

	const [optionId, setOptionId] = useState('');
	const [isSubmitting, setIsSubmitting] = useState(false);
	const [submissionMessage, setSubmissionMessage] = useState('');
	const resultRef = useFocusWhen(submissionMessage);
	const [formError, setFormError] = useState(null);
	const errorRef = useFocusWhen(formError);

	const submitAnswer = () => {
		if (!optionId) {
			setFormError({ message: localeMessages.choose_an_answer || 'Choose one answer' });
			return;
		}

		setIsSubmitting(true);
		setFormError(null);

		fetch(`${apiEndpoint}`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': csrfToken,
			},
			body: JSON.stringify({ token, option_id: Number(optionId) }),
		})
			.then(async (response) => {
				const data = await response.json();
				if (!response.ok) {
					throw new Error(typeof data.error === 'string' ? data.error : localeMessages.submission_error);
				}
				return data;
			})
			.then((data) => {
				setSubmissionMessage(data.message || localeMessages.submission_success || '');
			})
			.catch((error) => {
				setFormError({ message: error.message || localeMessages.submission_error });
			})
			.finally(() => {
				setIsSubmitting(false);
			});
	};

	return (
		<Layout>
			<Box
				sx={{
					width: '100%',
					maxWidth: 720,
					mx: 'auto',
					p: { xs: 2, md: 4 },
					borderRadius: 2,
					backgroundColor: 'background.paper',
				}}
				dir={direction}
			>
				{errorMessage ? (
					<Alert severity="error">
						<Typography variant="h6" component="h1">
							{localeMessages.error}: {errorMessage}{' '}
							{ref && `(Ref: ${ref})`}
						</Typography>
					</Alert>
				) : submissionMessage ? (
					<Box sx={{ textAlign: 'center' }}>
						<Alert severity="success">
							<Typography variant="h6" component="h1" ref={resultRef} tabIndex={-1} sx={{ outline: 'none' }}>{submissionMessage}</Typography>
						</Alert>
						<Box sx={{ mt: 5, fontSize: '0.8rem' }}>
							<Typography>{localeMessages.close_window_message}</Typography>
						</Box>
					</Box>
				) : (
					<>
						<Typography id="decision-title" variant="h4" component="h1" lang={contentLanguage} sx={{ mb: 2 }}>
							{decision?.title}
						</Typography>
						<Typography id="decision-prompt" lang={contentLanguage} sx={{ mb: 3, whiteSpace: 'pre-line' }}>
							{decision?.prompt}
						</Typography>

						{formError && (
							<Alert severity="error" ref={errorRef} tabIndex={-1} sx={{ mb: 2 }}>
								<Typography>{formError.message}</Typography>
							</Alert>
						)}

						<FormControl sx={{ width: '100%', mb: 3 }}>
							<RadioGroup
								aria-labelledby="decision-title decision-prompt"
								lang={contentLanguage}
								value={optionId}
								onChange={(event) => {
									setOptionId(event.target.value);
									setFormError(null);
								}}
							>
								{(decision?.options || []).map((option) => (
									<FormControlLabel
										key={option.id}
										value={String(option.id)}
										control={<Radio />}
										label={option.text}
										sx={{ py: 0.5 }}
									/>
								))}
							</RadioGroup>
						</FormControl>

						<Box sx={{ textAlign: 'center' }}>
							<Button
								variant="contained"
								onClick={submitAnswer}
								disabled={isSubmitting}
								sx={{ px: 3, fontSize: '1.1rem' }}
							>
								{localeMessages.submit}
							</Button>
						</Box>
					</>
				)}
			</Box>
		</Layout>
	);
};


export { Decision };

render({ children: <Decision /> });
