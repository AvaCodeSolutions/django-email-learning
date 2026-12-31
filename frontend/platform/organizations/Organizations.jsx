import Base from "../../src/components/Base";
import EmptyTableState from "../../src/components/EmptyTableState.jsx";
import Alert from "@mui/material/Alert"
import Box from "@mui/material/Box"
import Button from "@mui/material/Button"
import Chip from "@mui/material/Chip"
import Dialog from "@mui/material/Dialog"
import Grid from "@mui/material/Grid"
import IconButton from "@mui/material/IconButton"
import InputBase from "@mui/material/InputBase"
import LinearProgress from "@mui/material/LinearProgress"
import Link from "@mui/material/Link"
import MenuItem from "@mui/material/MenuItem"
import Pagination from "@mui/material/Pagination"
import Paper from "@mui/material/Paper"
import Select from "@mui/material/Select"
import TableContainer from "@mui/material/TableContainer"
import Table from "@mui/material/Table"
import TableHead from "@mui/material/TableHead"
import TableRow from "@mui/material/TableRow"
import TableBody from "@mui/material/TableBody"
import TableCell from "@mui/material/TableCell"
import Typography from "@mui/material/Typography"
import AddIcon from '@mui/icons-material/Add';
import PublicIcon from '@mui/icons-material/Public';
import DeleteIcon from '@mui/icons-material/Delete';
import EditIcon from '@mui/icons-material/Edit';
import PauseCircleOutlineIcon from '@mui/icons-material/PauseCircleOutlined';
import LockIcon from '@mui/icons-material/Lock';
import SearchIcon from '@mui/icons-material/Search';
import { useState, useEffect, useRef } from "react";
import render, { useAppContext } from "../../src/render";
import apiClient from "../../src/apiClient.js";
import { sanitizeEndpointUrl, sanitizeUrl } from '../../src/sanitizeUrl.js';
import { lazy, Suspense } from "react";

const OrganizationForm = lazy(() => import("./components/OrganizationForm.jsx"));

const PAGE_SIZE = 20;
const SEARCH_DEBOUNCE_MS = 300;

function Organizations() {
  const { localeMessages, direction, apiBaseUrl: rawApiBaseUrl, platformBaseUrl: rawPlatformBaseUrl, isPlatformAdmin, isOrganizationAdmin, canChangeOrganizationStatus } = useAppContext();
  const apiBaseUrl = sanitizeEndpointUrl(rawApiBaseUrl);
  const platformBaseUrl = sanitizeUrl(rawPlatformBaseUrl);
  const canEditOrganization = isPlatformAdmin || isOrganizationAdmin;
  const [dialogOpen, setDialogOpen] = useState(false);
  const [dialogContent, setDialogContent] = useState(null);
  const [organizations, setOrganizations] = useState([]);
  const [tableUpdates, setTableUpdates] = useState([]);

  const [searchInput, setSearchInput] = useState('');
  // Filters and page change together, so a new filter never requests the old page.
  const [query, setQuery] = useState({ search: '', status: '', page: 1 });
  const [totalPages, setTotalPages] = useState(1);
  const searchTimeoutRef = useRef(null);

  useEffect(() => {
    // Responses can arrive out of order while typing; only the latest one counts.
    let isCurrent = true;
    const params = new URLSearchParams({ page: query.page, page_size: PAGE_SIZE });
    if (query.search) params.set('search', query.search);
    if (query.status) params.set('status', query.status);
    apiClient.get(`${apiBaseUrl}/organizations/?${params.toString()}`)
    .then(data => {
      if (!isCurrent) return;
      setOrganizations(data.organizations);
      setTotalPages(data.total_pages);
      // The API serves the nearest valid page, e.g. after the last row of a page is deleted.
      setQuery(prev => prev.page === data.page ? prev : { ...prev, page: data.page });
    })
    .catch(error => {
      if (isCurrent) console.error('Error fetching organizations:', error);
    });
    return () => { isCurrent = false; };
  }, [tableUpdates, query]);

  useEffect(() => () => window.clearTimeout(searchTimeoutRef.current), []);

  const applySearch = (value) => {
    window.clearTimeout(searchTimeoutRef.current);
    const search = value.trim();
    setQuery(prev => prev.search === search ? prev : { ...prev, search, page: 1 });
  };

  const handleSearchChange = (event) => {
    const { value } = event.target;
    setSearchInput(value);
    window.clearTimeout(searchTimeoutRef.current);
    searchTimeoutRef.current = window.setTimeout(() => applySearch(value), SEARCH_DEBOUNCE_MS);
  };

  const handleSuccessFormSubmission = (data) => {
    setDialogOpen(false);
    setTableUpdates(prev => [...prev, data]);
  };

  const handleOrganizationCreated = () => {
    window.clearTimeout(searchTimeoutRef.current);
    setDialogOpen(false);
    setSearchInput('');
    // New organizations are listed last; the API resolves this to the last page.
    setQuery({ search: '', status: '', page: Number.MAX_SAFE_INTEGER });
  };

  const handleFailedFormSubmission = (error) => {
    console.error('Error creating organization:', error);
  };

  const goToUrl = (url) => {
    window.open(url, '_blank');
  }

  const deleteOrganization = (organizationId) => {
    apiClient.del(`${apiBaseUrl}/organizations/${organizationId}/`)
    .then(() => {
      console.log('Organization deleted successfully');
      setTableUpdates(prev => [...prev, { deletedOrganizationId: organizationId }]);
    })
    .catch(error => {
      console.error('Error deleting organization:', error);
    });
  }

  const htmlTag = document.getElementsByTagName("html")[0];

  const deleteConfirmationDialog = (organization) => {
    setDialogContent(
      <Box sx={{ p: 2 }}>
        <Typography variant="h6">{localeMessages["confirm_deletion"]}</Typography>
        <Alert severity="warning" variant="outlined" sx={{ mt: 1 }}>{localeMessages["are_you_sure_delete_org"].replace("ORGANIZATION_NAME", organization.name)}</Alert>
        <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 2 }}>
          <Button onClick={() => setDialogOpen(false)} sx={{ mr: 1 }}>{localeMessages["cancel"]}</Button>
          <Button variant="contained" color="error" onClick={() => {
            deleteOrganization(organization.id);
            setDialogOpen(false);
          }}>{localeMessages["delete"]}</Button>
        </Box>
      </Box>
    );
    setDialogOpen(true);
  }

  return (
    <Base breadCrumbList={[{label: localeMessages["organizations"], href: '#'}]} showOrganizationSwitcher={false}>
      <Grid size={12} sx={{ py: 2, pl: { xs: 0, sm: 2 } }}>
        <Box sx={{ p: { xs: 1, sm: 2 }, backgroundColor: 'background.box', boxShadow: '0 1px 2px rgba(0,0,0,0.04), 0 1px 4px rgba(0,0,0,0.04)', borderRadius: { xs: 0, sm: 2 }, minHeight: 300 }}>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2, alignItems: 'center' }}>
          <Paper
            variant="outlined"
            sx={{ px: 0.5, display: 'flex', alignItems: 'center', width: { xs: '100%', sm: 320 }, height: 40, boxSizing: 'border-box' }}
          >
            <SearchIcon fontSize="small" sx={{ mx: 0.75, color: 'text.secondary' }} />
            <InputBase
              type="search"
              sx={{ flex: 1, fontSize: '0.875rem' }}
              placeholder={localeMessages["search_organizations"]}
              inputProps={{ 'aria-label': localeMessages["search_organizations"] }}
              value={searchInput}
              onChange={handleSearchChange}
              onKeyDown={(event) => { if (event.key === 'Enter') applySearch(searchInput); }}
            />
          </Paper>
          <Select
            size="small"
            displayEmpty
            value={query.status}
            onChange={(event) => setQuery(prev => ({ ...prev, status: event.target.value, page: 1 }))}
            inputProps={{ 'aria-label': localeMessages["organization_status"] }}
            sx={{ height: 40, minWidth: 150, fontSize: '0.875rem', backgroundColor: 'background.paper' }}
          >
            <MenuItem value="">{localeMessages["all_statuses"]}</MenuItem>
            <MenuItem value="active">{localeMessages["organization_status_active"]}</MenuItem>
            <MenuItem value="inactive">{localeMessages["organization_status_inactive"]}</MenuItem>
          </Select>
          {isPlatformAdmin && <Button variant="contained" startIcon={<AddIcon sx={{ marginLeft: direction == 'rtl' ? 1 : 0 }} />} sx={{ height: 40, marginInlineStart: 'auto' }} onClick={() => {
            setDialogContent(<Suspense fallback={<Box sx={{ p: 2 }}><LinearProgress /></Box>}><OrganizationForm
              successCallback={handleOrganizationCreated}
              failureCallback={handleFailedFormSubmission}
              cancelCallback={() => setDialogOpen(false)}
              createMode={true}
            /></Suspense>);
            setDialogOpen(true);
          }}>{localeMessages["add_organization"]}</Button>}
        </Box>

        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell dir={htmlTag.dir} sx={{ textAlign: htmlTag.dir === 'rtl' ? 'right' : 'left' }}>{localeMessages["name"]}</TableCell>
                <TableCell sx={{ width: '150px' }}>{localeMessages["actions"]}</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {organizations.length === 0 && (
                <EmptyTableState
                  colSpan={2}
                  message={localeMessages['no_organizations_found'] || 'No organizations found.'}
                />
              )}
              { organizations.map((org) => (
                <TableRow key={org.id}>
                  <TableCell dir={htmlTag.dir} sx={{ textAlign: htmlTag.dir === 'rtl' ? 'right' : 'left' }}>
                    <Link color='secondary.dark' href={`${platformBaseUrl}/organizations/${org.id}/`}>{org.name}</Link>
                    { org.status === 'inactive' && <Chip icon={<PauseCircleOutlineIcon fontSize="small" />} label={localeMessages["organization_status_inactive"]} color="warning" variant="outlined" size="small" sx={{ ml: 1 }} /> }
                    { !org.is_public && <Chip icon={<LockIcon fontSize="small" />} label={localeMessages["private"]} size="small" sx={{ ml: 1 }} /> }
                  </TableCell>
                  <TableCell>
                    { org.is_public && org.status !== 'inactive' ? <IconButton onClick={() => goToUrl(org.public_url)}><PublicIcon fontSize="small"/></IconButton> : <IconButton disabled><PublicIcon fontSize="small" sx={{ color: 'grey.300' }}/></IconButton> }
                    { canEditOrganization && (org.status !== 'inactive' || canChangeOrganizationStatus) && <IconButton onClick={() => {
                      setDialogContent(<Suspense fallback={<Box sx={{ p: 2 }}><LinearProgress /></Box>}><OrganizationForm
                        successCallback={handleSuccessFormSubmission}
                        failureCallback={handleFailedFormSubmission}
                        cancelCallback={() => setDialogOpen(false)}
                        createMode={false}
                        initialName={org.name}
                        initialDescription={org.description}
                        initialLogoUrl={org.logo}
                        initialLogoPath={org.logo_path}
                        initialSocialLinks={org.social_links}
                        initialIsPublic={org.is_public}
                        initialStatus={org.status}
                        initialBrandColor={org.brand_color}
                        organizationId={org.id}
                      /></Suspense>);
                      setDialogOpen(true);
                    }}><EditIcon fontSize="small"/></IconButton>}
                    { isPlatformAdmin && <IconButton onClick={() => deleteConfirmationDialog(org)}><DeleteIcon fontSize="small" /></IconButton>}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          </TableContainer>
          {totalPages > 1 && (
            <Pagination
              sx={{ mt: 2 }}
              count={totalPages}
              page={query.page}
              onChange={(_, page) => setQuery(prev => ({ ...prev, page }))}
            />
          )}

        </Box>

      </Grid>



      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm">
        {dialogContent}
      </Dialog>
    </Base>)
}

export default Organizations;

render({children: <Organizations />});
